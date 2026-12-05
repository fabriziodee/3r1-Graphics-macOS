import Foundation
import Metal

enum Wave16Error: Error {
    case failure(String)
}

enum Wave16Mode: String, CaseIterable {
    case reference
    case lowLatency
    case throughput
}

struct Wave16Plan {
    let batch: Int
    let direct: Bool

    static func select(
        mode: Wave16Mode,
        bytes: Int,
        unified: Bool
    ) -> Wave16Plan {

        let batch: Int

        switch mode {
        case .reference:
            batch = 1
        case .lowLatency:
            batch = 8
        case .throughput:
            batch = 32
        }

        return Wave16Plan(
            batch: batch,
            direct:
                mode != .reference &&
                unified &&
                bytes > 0 &&
                bytes <= 8 * 1024 * 1024
        )
    }
}

struct Wave16Result {
    let output: MTLBuffer
    let commandBuffers: Int
    let explicitBlitBytes: Int
    let plan: Wave16Plan
}

// Synchronous, tracked-buffer compute execution.
// The caller must not modify input during execution.

final class Wave16MetalExecutor {

    let device: MTLDevice
    private let queue: MTLCommandQueue
    private let pipeline: MTLComputePipelineState

    init(device: MTLDevice) throws {

        self.device = device

        guard let queue = device.makeCommandQueue()
        else {
            throw Wave16Error.failure("Queue unavailable")
        }

        self.queue = queue

        let source = """
        #include <metal_stdlib>
        using namespace metal;

        kernel void wave16_step(
            device const uint *src [[buffer(0)]],
            device uint *dst [[buffer(1)]],
            constant uint &step [[buffer(2)]],
            uint tid [[thread_position_in_grid]]
        ) {
            dst[tid] =
                src[tid] * 1664525u + step + tid;
        }
        """

        let library = try device.makeLibrary(
            source: source,
            options: nil
        )

        guard let function = library.makeFunction(
            name: "wave16_step"
        ) else {
            throw Wave16Error.failure("Kernel unavailable")
        }

        self.pipeline = try device.makeComputePipelineState(
            function: function
        )
    }

    func execute(
        input: MTLBuffer,
        elements: Int,
        passes: Int,
        mode: Wave16Mode
    ) throws -> Wave16Result {

        guard elements > 0,
              elements <= 8 * 1024 * 1024,
              passes > 0,
              passes <= 256
        else {
            throw Wave16Error.failure("Invalid workload")
        }

        let bytes = elements * MemoryLayout<UInt32>.stride

        guard input.length >= bytes,
              input.storageMode == .shared,
              input.hazardTrackingMode == .tracked,
              input.device.registryID == device.registryID,
              bytes <= device.maxBufferLength
        else {
            throw Wave16Error.failure(
                "Unsupported input resource"
            )
        }

        let plan = Wave16Plan.select(
            mode: mode,
            bytes: bytes,
            unified: device.hasUnifiedMemory
        )

        let sharedOptions: MTLResourceOptions = [
            .storageModeShared,
            .hazardTrackingModeTracked
        ]

        guard let a = device.makeBuffer(
            length: bytes,
            options: sharedOptions
        ),
        let b = device.makeBuffer(
            length: bytes,
            options: sharedOptions
        ) else {
            throw Wave16Error.failure("Allocation failed")
        }

        let source: MTLBuffer

        if plan.direct {
            source = input
        } else {
            guard let stagingTarget = device.makeBuffer(
                length: bytes,
                options: [
                    .storageModePrivate,
                    .hazardTrackingModeTracked
                ]
            ) else {
                throw Wave16Error.failure(
                    "Staging allocation failed"
                )
            }

            source = stagingTarget
        }

        var commands: [MTLCommandBuffer] = []
        var previous = source

        // Complete already-submitted work before returning
        // even if a subsequent encoding operation fails.
        defer {
            for command in commands {
                command.waitUntilCompleted()
            }
        }

        for first in stride(
            from: 0,
            to: passes,
            by: plan.batch
        ) {

            guard let command = queue.makeCommandBuffer()
            else {
                throw Wave16Error.failure(
                    "Command buffer unavailable"
                )
            }

            if first == 0 && !plan.direct {

                guard let blit = command.makeBlitCommandEncoder()
                else {
                    throw Wave16Error.failure("Blit unavailable")
                }

                blit.copy(
                    from: input,
                    sourceOffset: 0,
                    to: source,
                    destinationOffset: 0,
                    size: bytes
                )

                blit.endEncoding()
            }

            for pass in first..<min(
                first + plan.batch, passes
            ) {

                guard let encoder =
                    command.makeComputeCommandEncoder()
                else {
                    throw Wave16Error.failure(
                        "Encoder unavailable"
                    )
                }

                let destination = pass % 2 == 0 ? a : b

                encoder.setComputePipelineState(pipeline)
                encoder.setBuffer(previous, offset: 0, index: 0)
                encoder.setBuffer(destination, offset: 0, index: 1)

                var step = UInt32(pass + 1)

                encoder.setBytes(
                    &step,
                    length: 4,
                    index: 2
                )

                encoder.dispatchThreads(
                    MTLSize(
                        width: elements,
                        height: 1,
                        depth: 1
                    ),
                    threadsPerThreadgroup: MTLSize(
                        width: pipeline.threadExecutionWidth,
                        height: 1,
                        depth: 1
                    )
                )

                encoder.endEncoding()

                previous = destination
            }

            command.commit()
            commands.append(command)
        }

        for command in commands {
            command.waitUntilCompleted()

            guard command.status == .completed else {
                throw Wave16Error.failure(
                    "GPU execution failed"
                )
            }
        }

        return Wave16Result(
            output: previous,
            commandBuffers: commands.count,
            explicitBlitBytes: plan.direct ? 0 : bytes,
            plan: plan
        )
    }
}
