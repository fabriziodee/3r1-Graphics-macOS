import Foundation
import Metal
import Dispatch

enum DependencyError: Error {
    case failure(String)
}

func nowNS() -> UInt64 {
    DispatchTime.now().uptimeNanoseconds
}

func percentile(
    _ values: [Double],
    _ p: Double
) -> Double {
    let v = values.sorted()
    let index = max(
        0,
        Int(ceil(Double(v.count) * p)) - 1
    )
    return v[index]
}

func median(_ values: [Double]) -> Double {
    let v = values.sorted()
    let n = v.count
    if n % 2 == 0 {
        return (v[n / 2 - 1] + v[n / 2]) / 2
    }
    return v[n / 2]
}

func benchmark() throws {
    guard let device = MTLCreateSystemDefaultDevice(),
          let queue = device.makeCommandQueue()
    else {
        throw DependencyError.failure("Metal unavailable")
    }

    let shader = """
    #include <metal_stdlib>
    using namespace metal;

    kernel void dependency_step(
        device const uint *src [[buffer(0)]],
        device uint *dst [[buffer(1)]],
        constant uint &seed [[buffer(2)]],
        uint tid [[thread_position_in_grid]]
    ) {
        dst[tid] =
            src[tid] * 1664525u + seed + tid;
    }
    """

    let library = try device.makeLibrary(
        source: shader,
        options: nil
    )

    guard let function = library.makeFunction(
        name: "dependency_step"
    ) else {
        throw DependencyError.failure("Kernel unavailable")
    }

    let pipeline = try device.makeComputePipelineState(
        function: function
    )

    let passes = 32
    let repetitions = 30
    let batches = [1, 4, 8, 16, 32]

    print("GPU:", device.name)
    print("UNIFIED MEMORY:", device.hasUnifiedMemory)
    print("DEPENDENT PASSES:", passes)
    print("HAZARD TRACKING: TRACKED")
    print("BUFFER MODEL: SHARED PING-PONG")

    for elements in [4096, 65536] {

        let bytes = elements * 4

        let options: MTLResourceOptions = [
            .storageModeShared,
            .hazardTrackingModeTracked
        ]

        guard let a = device.makeBuffer(
            length: bytes,
            options: options
        ),
        let b = device.makeBuffer(
            length: bytes,
            options: options
        ) else {
            throw DependencyError.failure("Allocation failed")
        }

        let pa = a.contents().bindMemory(
            to: UInt32.self,
            capacity: elements
        )

        let pb = b.contents().bindMemory(
            to: UInt32.self,
            capacity: elements
        )

        func run(
            batch: Int,
            seed: UInt32
        ) throws -> (wall: Double, cpu: Double) {

            for i in 0..<elements {
                pa[i] = UInt32(i) ^ seed
                pb[i] = 0
            }

            var commands: [MTLCommandBuffer] = []

            let start = nowNS()

            for first in stride(
                from: 0,
                to: passes,
                by: batch
            ) {

                guard let command = queue.makeCommandBuffer()
                else {
                    throw DependencyError.failure(
                        "Command buffer unavailable"
                    )
                }

                for pass in first..<min(
                    first + batch, passes
                ) {

                    guard let encoder =
                        command.makeComputeCommandEncoder()
                    else {
                        throw DependencyError.failure(
                            "Encoder unavailable"
                        )
                    }

                    let src = pass % 2 == 0 ? a : b
                    let dst = pass % 2 == 0 ? b : a

                    encoder.setComputePipelineState(pipeline)
                    encoder.setBuffer(src, offset: 0, index: 0)
                    encoder.setBuffer(dst, offset: 0, index: 1)

                    var stepSeed = seed &+ UInt32(pass)

                    encoder.setBytes(
                        &stepSeed,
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
                }

                command.commit()
                commands.append(command)
            }

            let submitted = nowNS()

            for command in commands {
                command.waitUntilCompleted()

                guard command.status == .completed else {
                    throw DependencyError.failure(
                        "GPU execution failed"
                    )
                }
            }

            let finished = nowNS()

            // Full reference validation outside timed region.
            for i in 0..<elements {

                var current = UInt32(i) ^ seed
                var previous = current

                for pass in 0..<passes {
                    previous = current

                    current =
                        (current &* 1664525)
                        &+ seed
                        &+ UInt32(pass)
                        &+ UInt32(i)
                }

                guard pa[i] == current,
                      pb[i] == previous
                else {
                    throw DependencyError.failure(
                        "Dependency output mismatch: \(i)"
                    )
                }
            }

            return (
                Double(finished - start) / 1_000_000,
                Double(submitted - start) / 1_000_000
            )
        }

        print("\n===== DEPENDENT WORKLOAD =====")
        print("ELEMENTS:", elements)
        print("BUFFER BYTES TOTAL:", bytes * 2)

        for warmup in 0..<3 {
            for batch in batches {
                _ = try run(
                    batch: batch,
                    seed: UInt32(warmup + 1)
                )
            }
        }

        var wall: [Int: [Double]] = [:]
        var cpu: [Int: [Double]] = [:]

        for round in 0..<repetitions {

            let order = round % 2 == 0
                ? batches
                : Array(batches.reversed())

            for batch in order {

                let result = try run(
                    batch: batch,
                    seed: UInt32(round + 100)
                )

                wall[batch, default: []].append(result.wall)
                cpu[batch, default: []].append(result.cpu)
            }
        }

        let baseline = median(wall[1]!)

        for batch in batches {

            guard let w = wall[batch],
                  let c = cpu[batch],
                  w.count == repetitions,
                  c.count == repetitions
            else {
                throw DependencyError.failure(
                    "Incomplete samples"
                )
            }

            let p50 = median(w)

            print(
                "BATCH:", batch,
                "BUFFERS:", passes / batch,
                "WALL P50 MS:", p50,
                "WALL P95 MS:", percentile(w, 0.95),
                "CPU SUBMIT P50 MS:", median(c),
                "SPEEDUP:", baseline / p50
            )
        }

        let best = batches.min {
            median(wall[$0]!) < median(wall[$1]!)
        }!

        print("BEST P50 BATCH:", best)
        print(
            "BEST SPEEDUP:",
            baseline / median(wall[best]!)
        )
        print("DEPENDENCY OUTPUT: PASS")
        print("FINAL AND PREVIOUS BUFFER: EXACT")
    }

    print("\n===== FINAL BENCHMARK RESULTS =====")
    print("MEASURED SAMPLES: 300")
    print("GPU DEPENDENCY VALIDATION: PASS")
    print("RAW/WAR/WAW BUFFER REUSE: PASS")
    print("GAMEPLAY FPS CLAIM: NONE")
}

do {
    try benchmark()
} catch {
    print("BENCHMARK FAILED:", error)
    exit(1)
}
