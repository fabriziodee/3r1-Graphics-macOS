import Foundation
import Metal
import Darwin

func require(
    _ condition: Bool,
    _ message: String
) throws {
    guard condition else {
        throw Wave16Error.failure(message)
    }
}

@main
struct Wave16ExecutionTests {

    static func main() throws {

        guard let device = MTLCreateSystemDefaultDevice()
        else {
            throw Wave16Error.failure("Metal unavailable")
        }

        let executor = try Wave16MetalExecutor(
            device: device
        )

        let mib = 1024 * 1024

        try require(
            !Wave16Plan.select(
                mode: .reference,
                bytes: mib,
                unified: true
            ).direct,
            "Reference must retain staging"
        )

        try require(
            Wave16Plan.select(
                mode: .throughput,
                bytes: 8 * mib,
                unified: true
            ).direct,
            "8 MiB boundary failed"
        )

        try require(
            !Wave16Plan.select(
                mode: .throughput,
                bytes: 8 * mib + 4,
                unified: true
            ).direct,
            "Large resource fallback failed"
        )

        try require(
            !Wave16Plan.select(
                mode: .throughput,
                bytes: mib,
                unified: false
            ).direct,
            "Non-UMA fallback failed"
        )

        print("GPU:", device.name)
        print("POLICY CHECKS: 4 PASS")

        let workloads = [
            (4096, 32),
            (262144, 17),
            (2097152, 9),
            (8388608, 3)
        ]

        var passed = 0

        for (elements, passes) in workloads {

            let bytes = elements * 4

            guard let input = device.makeBuffer(
                length: bytes,
                options: [
                    .storageModeShared,
                    .hazardTrackingModeTracked
                ]
            ) else {
                throw Wave16Error.failure(
                    "Input allocation failed"
                )
            }

            let pointer = input.contents().bindMemory(
                to: UInt32.self,
                capacity: elements
            )

            for i in 0..<elements {
                pointer[i] = UInt32(i) ^ 0x12345678
            }

            for mode in Wave16Mode.allCases {

                let result = try executor.execute(
                    input: input,
                    elements: elements,
                    passes: passes,
                    mode: mode
                )

                let output = result.output.contents().bindMemory(
                    to: UInt32.self,
                    capacity: elements
                )

                for i in 0..<elements {

                    var expected =
                        UInt32(i) ^ 0x12345678

                    for pass in 0..<passes {
                        expected =
                            (expected &* 1664525)
                            &+ UInt32(pass + 1)
                            &+ UInt32(i)
                    }

                    if output[i] != expected {
                        throw Wave16Error.failure(
                            "Output mismatch at \(i)"
                        )
                    }

                    if pointer[i] != (
                        UInt32(i) ^ 0x12345678
                    ) {
                        throw Wave16Error.failure(
                            "Input modified unexpectedly"
                        )
                    }
                }

                let expectedBuffers =
                    (passes + result.plan.batch - 1)
                    / result.plan.batch

                try require(
                    result.commandBuffers == expectedBuffers,
                    "Command buffer count mismatch"
                )

                try require(
                    result.explicitBlitBytes ==
                        (result.plan.direct ? 0 : bytes),
                    "Blit accounting mismatch"
                )

                print(
                    "MODE:", mode.rawValue,
                    "BYTES:", bytes,
                    "PASSES:", passes,
                    "BATCH:", result.plan.batch,
                    "COMMAND BUFFERS:", result.commandBuffers,
                    "DIRECT:", result.plan.direct,
                    "BLIT BYTES:", result.explicitBlitBytes,
                    "OUTPUT: EXACT"
                )

                passed += 1
            }
        }

        try require(passed == 12, "Incomplete tests")

        print("EXECUTION INTEGRATION TESTS:", passed)
        print("GPU OUTPUT: EXACT")
        print("INPUT PRESERVATION: PASS")
        print("METAL EXECUTION CORE: PASS")
        print("EXTERNAL RUNTIME INTEGRATION: NOT YET")
        print("GAMEPLAY FPS CLAIM: NONE")
    }
}
