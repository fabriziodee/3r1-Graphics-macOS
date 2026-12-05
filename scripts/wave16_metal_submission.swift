import Foundation
import Metal
import Dispatch
import Darwin

enum BenchError: Error {
    case failure(String)
}

struct Measurement {
    let wallMS: Double
    let gpuMS: Double
}

func median(_ values: [Double]) -> Double {
    let sorted = values.sorted()
    let n = sorted.count

    if n % 2 == 0 {
        return (sorted[n / 2 - 1] + sorted[n / 2]) / 2
    }

    return sorted[n / 2]
}

func benchmark() throws {
    guard let device = MTLCreateSystemDefaultDevice(),
          let queue = device.makeCommandQueue()
    else {
        throw BenchError.failure("Metal unavailable")
    }

    let jobs = 32
    let elements = 65536
    let total = jobs * elements
    let bytes = total * MemoryLayout<UInt32>.stride
    let repetitions = 12

    let source = """
    #include <metal_stdlib>
    using namespace metal;

    kernel void synthetic_work(
        device uint *out [[buffer(0)]],
        constant uint &seed [[buffer(1)]],
        uint tid [[thread_position_in_grid]]
    ) {
        out[tid] = tid * 1664525u + seed;
    }
    """

    let library = try device.makeLibrary(
        source: source,
        options: nil
    )

    guard let function = library.makeFunction(
        name: "synthetic_work"
    ) else {
        throw BenchError.failure("Kernel unavailable")
    }

    let pipeline = try device.makeComputePipelineState(
        function: function
    )

    guard let output = device.makeBuffer(
        length: bytes,
        options: .storageModeShared
    ) else {
        throw BenchError.failure("Buffer allocation failed")
    }

    print("GPU:", device.name)
    print("UNIFIED MEMORY:", device.hasUnifiedMemory)
    print("JOBS:", jobs)
    print("ELEMENTS PER JOB:", elements)
    print("BUFFER BYTES:", bytes)
    print("MEASURED REPETITIONS:", repetitions)

    func run(
        batched: Bool,
        seed: UInt32
    ) throws -> Measurement {

        memset(output.contents(), 0, bytes)

        var buffers: [MTLCommandBuffer] = []

        let start = DispatchTime.now().uptimeNanoseconds

        let groups = batched ? 1 : jobs

        for group in 0..<groups {
            guard let command = queue.makeCommandBuffer()
            else {
                throw BenchError.failure(
                    "Command buffer unavailable"
                )
            }

            let first = batched ? 0 : group
            let last = batched ? jobs : group + 1

            for job in first..<last {

                guard let encoder =
                    command.makeComputeCommandEncoder()
                else {
                    throw BenchError.failure(
                        "Encoder unavailable"
                    )
                }

                encoder.setComputePipelineState(pipeline)

                encoder.setBuffer(
                    output,
                    offset: job * elements * 4,
                    index: 0
                )

                var value = seed &+ UInt32(job)

                encoder.setBytes(
                    &value,
                    length: 4,
                    index: 1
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
            }

            command.commit()
            buffers.append(command)
        }

        for command in buffers {
            command.waitUntilCompleted()

            guard command.status == .completed else {
                throw BenchError.failure(
                    "GPU command failed"
                )
            }
        }

        let end = DispatchTime.now().uptimeNanoseconds

        var gpuMS = 0.0

        for command in buffers {
            guard command.gpuStartTime > 0,
                  command.gpuEndTime > command.gpuStartTime
            else {
                throw BenchError.failure(
                    "GPU timing unavailable"
                )
            }

            gpuMS += (
                command.gpuEndTime - command.gpuStartTime
            ) * 1000
        }

        let pointer = output.contents().bindMemory(
            to: UInt32.self,
            capacity: total
        )

        for job in 0..<jobs {
            for i in 0..<elements {
                let expected =
                    (UInt32(i) &* 1664525)
                    &+ seed
                    &+ UInt32(job)

                if pointer[job * elements + i] != expected {
                    throw BenchError.failure(
                        "GPU output mismatch"
                    )
                }
            }
        }

        return Measurement(
            wallMS: Double(end - start) / 1_000_000,
            gpuMS: gpuMS
        )
    }

    print("===== WARMUP =====")

    for i in 0..<3 {
        _ = try run(
            batched: false,
            seed: UInt32(i + 1)
        )

        _ = try run(
            batched: true,
            seed: UInt32(i + 1)
        )
    }

    var baseline: [Measurement] = []
    var batched: [Measurement] = []

    print("===== MEASURED A/B =====")

    for i in 0..<repetitions {
        let seed = UInt32(i + 100)

        if i % 2 == 0 {
            baseline.append(try run(
                batched: false,
                seed: seed
            ))

            batched.append(try run(
                batched: true,
                seed: seed
            ))
        } else {
            batched.append(try run(
                batched: true,
                seed: seed
            ))

            baseline.append(try run(
                batched: false,
                seed: seed
            ))
        }

        print(
            "PAIR", i + 1,
            "BASELINE MS:",
            baseline[i].wallMS,
            "BATCHED MS:",
            batched[i].wallMS
        )
    }

    let baseWall = median(
        baseline.map { $0.wallMS }
    )

    let batchWall = median(
        batched.map { $0.wallMS }
    )

    let baseGPU = median(
        baseline.map { $0.gpuMS }
    )

    let batchGPU = median(
        batched.map { $0.gpuMS }
    )

    print("===== BENCHMARK RESULTS =====")

    print("BASELINE COMMAND BUFFERS:", jobs)
    print("BATCHED COMMAND BUFFERS: 1")
    print("BASELINE MEDIAN WALL MS:", baseWall)
    print("BATCHED MEDIAN WALL MS:", batchWall)
    print("BASELINE GPU SUM MEDIAN MS:", baseGPU)
    print("BATCHED GPU SUM MEDIAN MS:", batchGPU)

    print(
        "WALL SPEEDUP:",
        baseWall / batchWall
    )

    print(
        "WALL REDUCTION PERCENT:",
        (1 - batchWall / baseWall) * 100
    )

    print("GPU OUTPUT VALIDATION: PASS")
    print("NATIVE METAL BENCHMARK: PASS")
    print("GAMEPLAY FPS CLAIM: NONE")
}

do {
    try benchmark()
} catch {
    print("BENCHMARK FAILED:", error)
    exit(1)
}
