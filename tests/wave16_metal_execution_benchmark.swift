import Foundation
import Metal
import Dispatch

func wave16ClockNS() -> UInt64 {
    DispatchTime.now().uptimeNanoseconds
}

func wave16Median(_ values: [Double]) -> Double {
    let v = values.sorted()
    let n = v.count
    return n % 2 == 0
        ? (v[n / 2 - 1] + v[n / 2]) / 2
        : v[n / 2]
}

func wave16P95(_ values: [Double]) -> Double {
    let v = values.sorted()
    return v[max(
        0, Int(ceil(Double(v.count) * 0.95)) - 1
    )]
}

@main
struct Wave16EndToEnd {

    static func main() throws {

        guard let device = MTLCreateSystemDefaultDevice()
        else {
            throw Wave16Error.failure("Metal unavailable")
        }

        let executor = try Wave16MetalExecutor(
            device: device
        )

        let modes = Wave16Mode.allCases
        let repetitions = 20

        let workloads = [
            (4096, 32),
            (262144, 17),
            (2097152, 9),
            (8388608, 3)
        ]

        print("GPU:", device.name)
        print("UNIFIED MEMORY:", device.hasUnifiedMemory)
        print("PHYSICAL RAM:", ProcessInfo.processInfo.physicalMemory)
        print("SAMPLES PER MODE:", repetitions)

        var measured = 0

        for (elements, passes) in workloads {

            let bytes = elements * 4

            guard let input = device.makeBuffer(
                length: bytes,
                options: [
                    .storageModeShared,
                    .hazardTrackingModeTracked
                ]
            ) else {
                throw Wave16Error.failure("Allocation failed")
            }

            let pointer = input.contents().bindMemory(
                to: UInt32.self,
                capacity: elements
            )

            let seed: UInt32 = 0x12345678

            var expected = [UInt32](
                repeating: 0,
                count: elements
            )

            for i in 0..<elements {

                let original = UInt32(i) ^ seed
                pointer[i] = original

                var value = original

                for pass in 0..<passes {
                    value = (value &* 1664525)
                        &+ UInt32(pass + 1)
                        &+ UInt32(i)
                }

                expected[i] = value
            }

            func measure(
                _ mode: Wave16Mode
            ) throws -> Double {

                try autoreleasepool {

                    let start = wave16ClockNS()

                    let result = try executor.execute(
                        input: input,
                        elements: elements,
                        passes: passes,
                        mode: mode
                    )

                    let end = wave16ClockNS()

                    let output = result.output.contents()
                        .bindMemory(
                            to: UInt32.self,
                            capacity: elements
                        )

                    // Validation excluded from timed region.
                    for i in 0..<elements {

                        guard output[i] == expected[i],
                              pointer[i] == (UInt32(i) ^ seed)
                        else {
                            throw Wave16Error.failure(
                                "Output or input mismatch"
                            )
                        }
                    }

                    return Double(end - start) / 1_000_000
                }
            }

            print("\n===== EXECUTION WORKLOAD =====")
            print("INPUT BYTES:", bytes)
            print("DEPENDENT PASSES:", passes)

            for _ in 0..<3 {
                for mode in modes {
                    _ = try measure(mode)
                }
            }

            var results: [String: [Double]] = [:]

            for round in 0..<repetitions {

                let order = round % 2 == 0
                    ? modes
                    : Array(modes.reversed())

                let shift = round % order.count

                let rotated =
                    Array(order[shift...]) +
                    Array(order[..<shift])

                for mode in rotated {

                    let value = try measure(mode)

                    results[mode.rawValue, default: []]
                        .append(value)

                    measured += 1
                }
            }

            guard let baseline = results["reference"],
                  baseline.count == repetitions
            else {
                throw Wave16Error.failure(
                    "Missing reference results"
                )
            }

            let baseP50 = wave16Median(baseline)
            let baseP95 = wave16P95(baseline)

            for mode in modes {

                guard let samples = results[mode.rawValue],
                      samples.count == repetitions
                else {
                    throw Wave16Error.failure(
                        "Incomplete benchmark"
                    )
                }

                let plan = Wave16Plan.select(
                    mode: mode,
                    bytes: bytes,
                    unified: device.hasUnifiedMemory
                )

                let p50 = wave16Median(samples)
                let p95 = wave16P95(samples)

                print(
                    "MODE:", mode.rawValue,
                    "P50 MS:", p50,
                    "P95 MS:", p95,
                    "P50 SPEEDUP:", baseP50 / p50,
                    "P95 SPEEDUP:", baseP95 / p95,
                    "BATCH:", plan.batch,
                    "DIRECT:", plan.direct,
                    "OUTPUT: EXACT"
                )
            }
        }

        guard measured == 240 else {
            throw Wave16Error.failure("Wrong sample count")
        }

        print("\n===== FINAL BENCHMARK RESULTS =====")
        print("MEASURED SAMPLES:", measured)
        print("GPU OUTPUT: EXACT")
        print("INPUT PRESERVATION: PASS")
        print("EXECUTION CORE VALIDATION: PASS")
        print("EXTERNAL RUNTIME INTEGRATION: NOT YET")
        print("GAMEPLAY FPS CLAIM: NONE")
    }
}
