import Foundation
import Metal
import Dispatch

enum UMAError: Error {
    case failure(String)
}

struct Sample {
    let wall: Double
    let preparation: Double
    let gpu: Double
}

func monotonicNowNS() -> UInt64 {
    DispatchTime.now().uptimeNanoseconds
}

func milliseconds(_ a: UInt64, _ b: UInt64) -> Double {
    Double(b - a) / 1_000_000
}

func median(_ values: [Double]) -> Double {
    let sorted = values.sorted()
    let n = sorted.count

    return n % 2 == 0
        ? (sorted[n / 2 - 1] + sorted[n / 2]) / 2
        : sorted[n / 2]
}

func p95(_ values: [Double]) -> Double {
    let sorted = values.sorted()
    let index = max(
        0, Int(ceil(Double(sorted.count) * 0.95)) - 1
    )
    return sorted[index]
}

func benchmark() throws {
    guard let device = MTLCreateSystemDefaultDevice(),
          device.hasUnifiedMemory,
          let queue = device.makeCommandQueue()
    else {
        throw UMAError.failure("Unified Metal device unavailable")
    }

    let shader = """
    #include <metal_stdlib>
    using namespace metal;

    kernel void uma_transform(
        device const uint *src [[buffer(0)]],
        device uint *dst [[buffer(1)]],
        uint tid [[thread_position_in_grid]]
    ) {
        dst[tid] = (src[tid] * 1664525u) ^ 0xA5A5A5A5u;
    }
    """

    let library = try device.makeLibrary(
        source: shader,
        options: nil
    )

    guard let function = library.makeFunction(
        name: "uma_transform"
    ) else {
        throw UMAError.failure("Kernel unavailable")
    }

    let pipeline = try device.makeComputePipelineState(
        function: function
    )

    let repetitions = 20

    print("GPU:", device.name)
    print("UNIFIED MEMORY:", device.hasUnifiedMemory)
    print("PHYSICAL RAM BYTES:",
          ProcessInfo.processInfo.physicalMemory)
    print("SAMPLES PER MODE:", repetitions)

    for mib in [1, 8, 32] {

        let bytes = mib * 1024 * 1024
        let count = bytes / 4

        guard let shared = device.makeBuffer(
            length: bytes,
            options: [
                .storageModeShared,
                .hazardTrackingModeTracked
            ]
        ),
        let privateInput = device.makeBuffer(
            length: bytes,
            options: [
                .storageModePrivate,
                .hazardTrackingModeTracked
            ]
        ),
        let output = device.makeBuffer(
            length: bytes,
            options: [
                .storageModeShared,
                .hazardTrackingModeTracked
            ]
        ) else {
            throw UMAError.failure("Allocation failed")
        }

        let inputPtr = shared.contents().bindMemory(
            to: UInt32.self,
            capacity: count
        )

        let outputPtr = output.contents().bindMemory(
            to: UInt32.self,
            capacity: count
        )

        func run(
            staged: Bool,
            seed: UInt32
        ) throws -> Sample {

            // Clear previous output outside the timed region.
            for i in 0..<count {
                outputPtr[i] = 0
            }

            let start = monotonicNowNS()

            for i in 0..<count {
                inputPtr[i] = UInt32(i) ^ seed
            }

            let prepared = monotonicNowNS()

            guard let command = queue.makeCommandBuffer()
            else {
                throw UMAError.failure("Command unavailable")
            }

            if staged {
                guard let blit = command.makeBlitCommandEncoder()
                else {
                    throw UMAError.failure("Blit unavailable")
                }

                blit.copy(
                    from: shared,
                    sourceOffset: 0,
                    to: privateInput,
                    destinationOffset: 0,
                    size: bytes
                )

                blit.endEncoding()
            }

            guard let compute =
                command.makeComputeCommandEncoder()
            else {
                throw UMAError.failure("Compute unavailable")
            }

            compute.setComputePipelineState(pipeline)

            compute.setBuffer(
                staged ? privateInput : shared,
                offset: 0,
                index: 0
            )

            compute.setBuffer(
                output,
                offset: 0,
                index: 1
            )

            compute.dispatchThreads(
                MTLSize(width: count, height: 1, depth: 1),
                threadsPerThreadgroup: MTLSize(
                    width: pipeline.threadExecutionWidth,
                    height: 1,
                    depth: 1
                )
            )

            compute.endEncoding()

            command.commit()
            command.waitUntilCompleted()

            let finished = monotonicNowNS()

            guard command.status == .completed else {
                throw UMAError.failure("GPU execution failed")
            }

            guard command.gpuStartTime > 0,
                  command.gpuEndTime > command.gpuStartTime
            else {
                throw UMAError.failure("GPU timing unavailable")
            }

            // Full reference validation outside timed region.
            for i in 0..<count {
                let input = UInt32(i) ^ seed
                let expected =
                    (input &* 1664525) ^ 0xA5A5A5A5

                guard outputPtr[i] == expected else {
                    throw UMAError.failure(
                        "GPU output mismatch at \(i)"
                    )
                }
            }

            return Sample(
                wall: milliseconds(start, finished),
                preparation: milliseconds(start, prepared),
                gpu: (
                    command.gpuEndTime -
                    command.gpuStartTime
                ) * 1000
            )
        }

        for i in 0..<3 {
            _ = try run(staged: true, seed: UInt32(i + 1))
            _ = try run(staged: false, seed: UInt32(i + 1))
        }

        var stagedSamples: [Sample] = []
        var directSamples: [Sample] = []

        for i in 0..<repetitions {
            let seed = UInt32(i + 100)

            if i % 2 == 0 {
                stagedSamples.append(
                    try run(staged: true, seed: seed)
                )

                directSamples.append(
                    try run(staged: false, seed: seed)
                )
            } else {
                directSamples.append(
                    try run(staged: false, seed: seed)
                )

                stagedSamples.append(
                    try run(staged: true, seed: seed)
                )
            }
        }

        let stagedWall = median(
            stagedSamples.map { $0.wall }
        )

        let directWall = median(
            directSamples.map { $0.wall }
        )

        print("\n===== UMA WORKLOAD =====")
        print("INPUT MIB:", mib)
        print("ELEMENTS:", count)
        print("STAGED P50 MS:", stagedWall)
        print("DIRECT P50 MS:", directWall)

        print("STAGED P95 MS:",
              p95(stagedSamples.map { $0.wall }))

        print("DIRECT P95 MS:",
              p95(directSamples.map { $0.wall }))

        print("STAGED CPU PREPARATION P50 MS:",
              median(stagedSamples.map { $0.preparation }))

        print("DIRECT CPU PREPARATION P50 MS:",
              median(directSamples.map { $0.preparation }))

        print("STAGED GPU P50 MS:",
              median(stagedSamples.map { $0.gpu }))

        print("DIRECT GPU P50 MS:",
              median(directSamples.map { $0.gpu }))

        print("WALL SPEEDUP:", stagedWall / directWall)
        print("EXPLICIT BLIT BYTES AVOIDED:", bytes)
        print("EXTRA LOGICAL BUFFER BYTES AVOIDABLE:", bytes)
        print("GPU OUTPUT: EXACT")
    }

    print("\n===== FINAL BENCHMARK RESULTS =====")
    print("MEASURED CONFIGURATIONS: 6")
    print("MEASURED SAMPLES: 120")
    print("UMA DIRECT ACCESS: PASS")
    print("GPU OUTPUT VALIDATION: PASS")
    print("GAMEPLAY FPS CLAIM: NONE")
}

do {
    try benchmark()
} catch {
    print("BENCHMARK FAILED:", error)
    exit(1)
}
