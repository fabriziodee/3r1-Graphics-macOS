import Foundation
import Metal
import Dispatch

enum BenchError: Error {
    case failure(String)
}

struct Sample {
    let wall: Double
    let cpu: Double
    let gpu: Double
}

func monotonicNowNS() -> UInt64 {
    DispatchTime.now().uptimeNanoseconds
}

func elapsed(_ start: UInt64, _ end: UInt64) -> Double {
    Double(end - start) / 1_000_000
}

func median(_ values: [Double]) -> Double {
    let v = values.sorted()
    let n = v.count
    if n % 2 == 0 {
        return (v[n / 2 - 1] + v[n / 2]) / 2
    }
    return v[n / 2]
}

func p95(_ values: [Double]) -> Double {
    let v = values.sorted()
    let index = max(0, Int(ceil(Double(v.count) * 0.95)) - 1)
    return v[index]
}

func runBenchmark() throws {

    guard let device = MTLCreateSystemDefaultDevice(),
          let queue = device.makeCommandQueue()
    else {
        throw BenchError.failure("Metal unavailable")
    }

    let shader = """
    #include <metal_stdlib>
    using namespace metal;

    kernel void work(
        device uint *out [[buffer(0)]],
        constant uint &seed [[buffer(1)]],
        uint tid [[thread_position_in_grid]]
    ) {
        out[tid] = tid * 1664525u + seed;
    }
    """

    let library = try device.makeLibrary(
        source: shader,
        options: nil
    )

    guard let function = library.makeFunction(name: "work")
    else {
        throw BenchError.failure("Kernel unavailable")
    }

    let pipeline = try device.makeComputePipelineState(
        function: function
    )

    let jobs = 32
    let repetitions = 40
    let batches = [1, 2, 4, 8, 16, 32]

    print("GPU:", device.name)
    print("UNIFIED MEMORY:", device.hasUnifiedMemory)
    print("JOBS:", jobs)
    print("SAMPLES PER CONFIGURATION:", repetitions)

    for elements in [4096, 65536] {

        let total = jobs * elements
        let bytes = total * MemoryLayout<UInt32>.stride

        guard let output = device.makeBuffer(
            length: bytes,
            options: .storageModeShared
        ) else {
            throw BenchError.failure("Allocation failed")
        }

        func measure(
            batchSize: Int,
            seed: UInt32
        ) throws -> Sample {

            let pointer = output.contents().bindMemory(
                to: UInt32.self,
                capacity: total
            )

            for i in 0..<total {
                pointer[i] = 0
            }

            var commands: [MTLCommandBuffer] = []

            let start = monotonicNowNS()

            for first in stride(
                from: 0,
                to: jobs,
                by: batchSize
            ) {

                guard let command = queue.makeCommandBuffer()
                else {
                    throw BenchError.failure(
                        "Command buffer unavailable"
                    )
                }

                for job in first..<min(first + batchSize, jobs) {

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
                commands.append(command)
            }

            let submitted = monotonicNowNS()

            for command in commands {
                command.waitUntilCompleted()

                guard command.status == .completed else {
                    throw BenchError.failure(
                        "GPU execution failed"
                    )
                }
            }

            let completed = monotonicNowNS()

            var gpu = 0.0

            for command in commands {
                guard command.gpuStartTime > 0,
                      command.gpuEndTime > command.gpuStartTime
                else {
                    throw BenchError.failure(
                        "Invalid GPU timing"
                    )
                }

                gpu += (
                    command.gpuEndTime -
                    command.gpuStartTime
                ) * 1000
            }

            for job in 0..<jobs {
                for i in 0..<elements {

                    let expected =
                        (UInt32(i) &* 1664525)
                        &+ seed
                        &+ UInt32(job)

                    guard pointer[job * elements + i]
                        == expected
                    else {
                        throw BenchError.failure(
                            "Output mismatch"
                        )
                    }
                }
            }

            return Sample(
                wall: elapsed(start, completed),
                cpu: elapsed(start, submitted),
                gpu: gpu
            )
        }

        print("\n===== WORKLOAD =====")
        print("ELEMENTS PER JOB:", elements)
        print("TOTAL ELEMENTS:", total)
        print("BUFFER BYTES:", bytes)

        for round in 0..<3 {
            for batch in batches {
                _ = try measure(
                    batchSize: batch,
                    seed: UInt32(round + 1)
                )
            }
        }

        var results: [Int: [Sample]] = [:]

        for round in 0..<repetitions {

            let order = round % 2 == 0
                ? batches
                : Array(batches.reversed())

            let shift = round % order.count

            let rotated =
                Array(order[shift...]) +
                Array(order[..<shift])

            for batch in rotated {

                let sample = try measure(
                    batchSize: batch,
                    seed: UInt32(round + 100)
                )

                results[batch, default: []].append(sample)
            }
        }

        guard let base = results[1],
              base.count == repetitions
        else {
            throw BenchError.failure("Missing baseline")
        }

        let baseline = median(base.map { $0.wall })

        var bestBatch = 1
        var bestMedian = baseline

        var bestP95Batch = 1
        var bestP95 = p95(base.map { $0.wall })

        print("===== BATCH SWEEP RESULTS =====")

        for batch in batches {

            guard let samples = results[batch],
                  samples.count == repetitions
            else {
                throw BenchError.failure(
                    "Incomplete sample collection"
                )
            }

            let wall = median(samples.map { $0.wall })
            let tail = p95(samples.map { $0.wall })
            let cpu = median(samples.map { $0.cpu })
            let gpu = median(samples.map { $0.gpu })

            print(
                "BATCH:", batch,
                "BUFFERS:", jobs / batch,
                "WALL P50 MS:", wall,
                "WALL P95 MS:", tail,
                "CPU SUBMIT P50 MS:", cpu,
                "GPU SUM P50 MS:", gpu,
                "SPEEDUP:", baseline / wall
            )

            if wall < bestMedian {
                bestMedian = wall
                bestBatch = batch
            }

            if tail < bestP95 {
                bestP95 = tail
                bestP95Batch = batch
            }
        }

        print("BEST P50 BATCH:", bestBatch)
        print("BEST P50 MS:", bestMedian)
        print("BEST P95 BATCH:", bestP95Batch)
        print("BEST P95 MS:", bestP95)
        print("BEST MEDIAN SPEEDUP:", baseline / bestMedian)
        print("WORKLOAD OUTPUT VALIDATION: PASS")
    }

    print("\n===== FINAL BENCHMARK RESULTS =====")
    print("MEASURED CONFIGURATIONS: 12")
    print("TOTAL MEASURED SAMPLES: 480")
    print("GPU OUTPUT VALIDATION: PASS")
    print("ADAPTIVE BATCH SWEEP: PASS")
    print("GAMEPLAY FPS CLAIM: NONE")
}

do {
    try runBenchmark()
} catch {
    print("BENCHMARK FAILED:", error)
    exit(1)
}
