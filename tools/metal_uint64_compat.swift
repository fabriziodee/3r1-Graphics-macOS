import Foundation
import Metal

guard let gpu = MTLCreateSystemDefaultDevice(),
      let queue = gpu.makeCommandQueue()
else {
    fatalError("Metal unavailable")
}

print("===== WAVE 13.2 UINT64 ENGINE =====")
print("GPU:", gpu.name)

let source = """
#include <metal_stdlib>
using namespace metal;

kernel void compat64(
    device const ulong *initial [[buffer(0)]],
    device const uint *offsets [[buffer(1)]],
    device const ulong *ops [[buffer(2)]],
    device ulong *previous [[buffer(3)]],
    device ulong *result [[buffer(4)]],
    constant uint &count [[buffer(5)]],
    uint id [[thread_position_in_grid]]
) {
    if (id >= count) return;

    ulong v = initial[id];
    const ulong sign = 0x8000000000000000ul;

    for (uint i = offsets[id];
         i < offsets[id + 1]; ++i) {

        ulong code = ops[i * 3];
        ulong x = ops[i * 3 + 1];
        ulong cmp = ops[i * 3 + 2];

        previous[i] = v;

        switch (code) {
            case 0: v += x; break;
            case 1: v -= x; break;
            case 2: v &= x; break;
            case 3: v |= x; break;
            case 4: v ^= x; break;

            case 5:
                if ((x ^ sign) < (v ^ sign)) v = x;
                break;

            case 6:
                if ((x ^ sign) > (v ^ sign)) v = x;
                break;

            case 7: v = min(v, x); break;
            case 8: v = max(v, x); break;
            case 9: v = x; break;

            case 10:
                if (v == cmp) v = x;
                break;
        }
    }

    result[id] = v;
}
"""

let library = try gpu.makeLibrary(
    source: source, options: nil
)

let pipeline = try gpu.makeComputePipelineState(
    function: library.makeFunction(name: "compat64")!
)

func reference(
    _ v: UInt64,
    _ code: UInt64,
    _ x: UInt64,
    _ cmp: UInt64
) -> UInt64 {
    switch code {
    case 0: return v &+ x
    case 1: return v &- x
    case 2: return v & x
    case 3: return v | x
    case 4: return v ^ x

    case 5:
        return Int64(bitPattern: x)
             < Int64(bitPattern: v) ? x : v

    case 6:
        return Int64(bitPattern: x)
             > Int64(bitPattern: v) ? x : v

    case 7: return min(v, x)
    case 8: return max(v, x)
    case 9: return x
    case 10: return v == cmp ? x : v

    default: fatalError("Invalid operation")
    }
}

func buffer<T>(_ values: [T]) -> MTLBuffer {
    values.withUnsafeBytes {
        gpu.makeBuffer(
            bytes: $0.baseAddress!,
            length: $0.count,
            options: .storageModeShared
        )!
    }
}

func run(
    _ name: String,
    initial: [UInt64],
    groups: [[UInt64]]
) {
    precondition(initial.count == groups.count)
    precondition(!initial.isEmpty)

    var offsets: [UInt32] = [0]
    var operations: [UInt64] = []
    var expectedOld: [UInt64] = []
    var expectedFinal: [UInt64] = []

    for k in initial.indices {
        var v = initial[k]
        let group = groups[k]

        precondition(group.count % 3 == 0)

        for i in stride(
            from: 0, to: group.count, by: 3
        ) {
            expectedOld.append(v)

            v = reference(
                v, group[i],
                group[i + 1], group[i + 2]
            )
        }

        operations += group
        offsets.append(UInt32(operations.count / 3))
        expectedFinal.append(v)
    }

    let total = operations.count / 3

    let old = gpu.makeBuffer(
        length: total * 8,
        options: .storageModeShared
    )!

    let final = gpu.makeBuffer(
        length: initial.count * 8,
        options: .storageModeShared
    )!

    var count = UInt32(initial.count)

    let cmd = queue.makeCommandBuffer()!
    let enc = cmd.makeComputeCommandEncoder()!

    enc.setComputePipelineState(pipeline)
    enc.setBuffer(buffer(initial), offset: 0, index: 0)
    enc.setBuffer(buffer(offsets), offset: 0, index: 1)
    enc.setBuffer(buffer(operations), offset: 0, index: 2)
    enc.setBuffer(old, offset: 0, index: 3)
    enc.setBuffer(final, offset: 0, index: 4)
    enc.setBytes(&count, length: 4, index: 5)

    enc.dispatchThreads(
        MTLSize(width: initial.count,
                height: 1, depth: 1),
        threadsPerThreadgroup:
            MTLSize(width: 32, height: 1, depth: 1)
    )

    enc.endEncoding()
    cmd.commit()
    cmd.waitUntilCompleted()

    precondition(cmd.status == .completed)

    let oldValues = old.contents()
        .bindMemory(to: UInt64.self, capacity: total)

    let finalValues = final.contents()
        .bindMemory(to: UInt64.self,
                    capacity: initial.count)

    for i in expectedOld.indices {
        precondition(
            oldValues[i] == expectedOld[i],
            "Previous value mismatch"
        )
    }

    for i in expectedFinal.indices {
        precondition(
            finalValues[i] == expectedFinal[i],
            "Final value mismatch"
        )
    }

    print(name, "PASS",
          "addresses=\(initial.count)",
          "operations=\(total)")
}

run("ADD_CARRY",
    initial: [0xFFFFFFFF],
    groups: [[0, 1, 0]])

run("OVERFLOW",
    initial: [UInt64.max],
    groups: [[0, 1, 0]])

run("SUB_BORROW",
    initial: [0x100000000],
    groups: [[1, 1, 0]])

run("CAS_SUCCESS_FAILURE",
    initial: [42],
    groups: [[10, 99, 42, 10, 7, 42]])

run("SIGNED_MIN_MAX",
    initial: [UInt64.max],
    groups: [[5, 0x8000000000000000, 0,
              6, 0x7FFFFFFFFFFFFFFF, 0]])

run("BITWISE_SWAP",
    initial: [0xFFFFFFFF00000000],
    groups: [[2, UInt64.max, 0,
              3, 0xFFFF, 0,
              4, 0x1234, 0,
              9, 0x123456789ABCDEF0, 0]])

var seed: UInt64 = 123456789

func next() -> UInt64 {
    seed ^= seed << 13
    seed ^= seed >> 7
    seed ^= seed << 17
    return seed
}

var initial: [UInt64] = []
var groups: [[UInt64]] = []

for _ in 0..<4096 {
    initial.append(next())

    var ops: [UInt64] = []

    for _ in 0..<256 {
        ops += [next() % 11, next(), next()]
    }

    groups.append(ops)
}

run("PARALLEL_MIXED",
    initial: initial,
    groups: groups)

print("===== WAVE 13.2 VALIDATION PASS =====")

// WAVE_13_3_QUEUE

let producerSource = """
#include <metal_stdlib>
using namespace metal;

kernel void produce(
    device atomic_uint *counters [[buffer(0)]],
    device ulong *operations [[buffer(1)]],
    device uint *tickets [[buffer(2)]],
    constant uint &addresses [[buffer(3)]],
    constant uint &perAddress [[buffer(4)]],
    uint id [[thread_position_in_grid]]
) {
    if (id >= addresses * perAddress) return;

    uint address = id % addresses;

    uint ticket = atomic_fetch_add_explicit(
        counters + address,
        1u,
        memory_order_relaxed
    );

    if (ticket >= perAddress) return;

    uint slot = address * perAddress + ticket;

    operations[slot * 3] = 0;
    operations[slot * 3 + 1] = 1;
    operations[slot * 3 + 2] = 0;

    tickets[id] = slot;
}
"""

let producerLibrary = try gpu.makeLibrary(
    source: producerSource,
    options: nil
)

let producerPipeline = try gpu.makeComputePipelineState(
    function: producerLibrary.makeFunction(name: "produce")!
)

func queueTest(_ name: String,
               addresses: Int,
               perAddress: Int) {

    let total = addresses * perAddress

    let counters = buffer(
        [UInt32](repeating: 0, count: addresses)
    )

    let records = gpu.makeBuffer(
        length: total * 24,
        options: .storageModeShared
    )!

    let tickets = gpu.makeBuffer(
        length: total * 4,
        options: .storageModeShared
    )!

    memset(tickets.contents(), 0xFF, total * 4)

    var a = UInt32(addresses)
    var p = UInt32(perAddress)

    let producer = queue.makeCommandBuffer()!
    let enc = producer.makeComputeCommandEncoder()!

    enc.setComputePipelineState(producerPipeline)
    enc.setBuffer(counters, offset: 0, index: 0)
    enc.setBuffer(records, offset: 0, index: 1)
    enc.setBuffer(tickets, offset: 0, index: 2)
    enc.setBytes(&a, length: 4, index: 3)
    enc.setBytes(&p, length: 4, index: 4)

    enc.dispatchThreads(
        MTLSize(width: total, height: 1, depth: 1),
        threadsPerThreadgroup:
            MTLSize(width: 32, height: 1, depth: 1)
    )

    enc.endEncoding()
    producer.commit()
    producer.waitUntilCompleted()

    precondition(producer.status == .completed)

    let counterValues = counters.contents()
        .bindMemory(to: UInt32.self, capacity: addresses)

    for i in 0..<addresses {
        precondition(counterValues[i] == p)
    }

    let ticketValues = tickets.contents()
        .bindMemory(to: UInt32.self, capacity: total)

    var seen = [Bool](repeating: false, count: total)

    for i in 0..<total {
        let slot = Int(ticketValues[i])
        precondition(slot < total)
        precondition(!seen[slot])
        precondition(slot / perAddress == i % addresses)
        seen[slot] = true
    }

    let start: UInt64 = 0xFFFFFFFF

    let input = buffer(
        [UInt64](repeating: start, count: addresses)
    )

    let offsets = buffer(
        (0...addresses).map {
            UInt32($0 * perAddress)
        }
    )

    let previous = gpu.makeBuffer(
        length: total * 8,
        options: .storageModeShared
    )!

    let results = gpu.makeBuffer(
        length: addresses * 8,
        options: .storageModeShared
    )!

    let consumer = queue.makeCommandBuffer()!
    let consume = consumer.makeComputeCommandEncoder()!

    consume.setComputePipelineState(pipeline)
    consume.setBuffer(input, offset: 0, index: 0)
    consume.setBuffer(offsets, offset: 0, index: 1)
    consume.setBuffer(records, offset: 0, index: 2)
    consume.setBuffer(previous, offset: 0, index: 3)
    consume.setBuffer(results, offset: 0, index: 4)
    consume.setBytes(&a, length: 4, index: 5)

    consume.dispatchThreads(
        MTLSize(width: addresses, height: 1, depth: 1),
        threadsPerThreadgroup:
            MTLSize(width: 32, height: 1, depth: 1)
    )

    consume.endEncoding()
    consumer.commit()
    consumer.waitUntilCompleted()

    precondition(consumer.status == .completed)

    let old = previous.contents()
        .bindMemory(to: UInt64.self, capacity: total)

    let final = results.contents()
        .bindMemory(to: UInt64.self, capacity: addresses)

    for i in 0..<total {
        precondition(
            old[i] == start + UInt64(i % perAddress)
        )
    }

    for i in 0..<addresses {
        precondition(
            final[i] == start + UInt64(perAddress)
        )
    }

    let producerMs = (
        producer.gpuEndTime - producer.gpuStartTime
    ) * 1000

    let consumerMs = (
        consumer.gpuEndTime - consumer.gpuStartTime
    ) * 1000

    print(name, "PASS")
    print("Operations:", total)
    print("Producer GPU ms:", producerMs)
    print("Consumer GPU ms:", consumerMs)
}

print("===== WAVE 13.3 GPU QUEUE =====")

queueTest("SAME_ADDRESS_CONTENTION",
          addresses: 1,
          perAddress: 65536)

queueTest("MULTI_ADDRESS_CONTENTION",
          addresses: 1024,
          perAddress: 1024)

print("===== WAVE 13.3 VALIDATION PASS =====")

// WAVE_13_4_RENDER_BRIDGE

let renderSource = """
#include <metal_stdlib>
using namespace metal;

vertex float4 bridgeVertex(
    uint id [[vertex_id]]
) {
    const float2 positions[3] = {
        float2(-1,-1),
        float2(3,-1),
        float2(-1,3)
    };

    return float4(positions[id], 0, 1);
}

fragment float4 bridgeProduce(
    float4 pos [[position]],
    device atomic_uint *counters [[buffer(0)]],
    device ulong *operations [[buffer(1)]],
    device uint *tickets [[buffer(2)]]
) {
    uint x = uint(pos.x);
    uint y = uint(pos.y);
    uint id = y * 64 + x;

    uint ticket = atomic_fetch_add_explicit(
        counters + x, 1u, memory_order_relaxed
    );

    if (ticket < 64) {
        uint slot = x * 64 + ticket;

        operations[slot * 3] = 0;
        operations[slot * 3 + 1] = 1;
        operations[slot * 3 + 2] = 0;

        tickets[id] = slot;
    }

    return float4(0,0,0,1);
}

fragment float4 bridgeVerify(
    float4 pos [[position]],
    device const uint *tickets [[buffer(0)]],
    device const ulong *previous [[buffer(1)]],
    device const ulong *results [[buffer(2)]]
) {
    uint x = uint(pos.x);
    uint y = uint(pos.y);
    uint id = y * 64 + x;

    uint slot = tickets[id];

    if (slot >= 4096 || slot / 64 != x)
        return float4(1,0,0,1);

    ulong base = 0xFFFFFFFFul;

    bool valid =
        previous[slot] == base + ulong(slot % 64)
        && results[x] == base + 64ul;

    return valid
        ? float4(0,1,0,1)
        : float4(1,0,0,1);
}
"""

let bridgeLibrary = try gpu.makeLibrary(
    source: renderSource, options: nil
)

func bridgePSO(
    _ fragmentName: String
) throws -> MTLRenderPipelineState {

    let d = MTLRenderPipelineDescriptor()

    d.vertexFunction = bridgeLibrary.makeFunction(
        name: "bridgeVertex"
    )

    d.fragmentFunction = bridgeLibrary.makeFunction(
        name: fragmentName
    )

    d.colorAttachments[0].pixelFormat = .rgba8Unorm

    return try gpu.makeRenderPipelineState(
        descriptor: d
    )
}

let renderProducer = try bridgePSO("bridgeProduce")
let renderVerifier = try bridgePSO("bridgeVerify")

let bridgeCounters = buffer(
    [UInt32](repeating: 0, count: 64)
)

let bridgeInitial = buffer(
    [UInt64](repeating: 0xFFFFFFFF, count: 64)
)

let bridgeOffsets = buffer(
    (0...64).map { UInt32($0 * 64) }
)

let bridgeOperations = gpu.makeBuffer(
    length: 4096 * 24,
    options: .storageModeShared
)!

let bridgeTickets = gpu.makeBuffer(
    length: 4096 * 4,
    options: .storageModeShared
)!

memset(bridgeTickets.contents(), 0xFF, 4096 * 4)

let bridgeOld = gpu.makeBuffer(
    length: 4096 * 8,
    options: .storageModeShared
)!

let bridgeResults = gpu.makeBuffer(
    length: 64 * 8,
    options: .storageModeShared
)!

let td = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .rgba8Unorm,
    width: 64,
    height: 64,
    mipmapped: false
)

td.usage = [.renderTarget]
td.storageMode = .private

let bridgeTarget = gpu.makeTexture(descriptor: td)!

let bridgeReadback = gpu.makeBuffer(
    length: 64 * 64 * 4,
    options: .storageModeShared
)!

let bridgeCommand = queue.makeCommandBuffer()!

func bridgePass() -> MTLRenderPassDescriptor {
    let p = MTLRenderPassDescriptor()
    p.colorAttachments[0].texture = bridgeTarget
    p.colorAttachments[0].loadAction = .clear
    p.colorAttachments[0].storeAction = .store
    p.colorAttachments[0].clearColor =
        MTLClearColorMake(1,0,0,1)
    return p
}

// Pass 1: Fragment Shader produces requests.

let draw1 = bridgeCommand.makeRenderCommandEncoder(
    descriptor: bridgePass()
)!

draw1.setRenderPipelineState(renderProducer)
draw1.setFragmentBuffer(bridgeCounters, offset: 0, index: 0)
draw1.setFragmentBuffer(bridgeOperations, offset: 0, index: 1)
draw1.setFragmentBuffer(bridgeTickets, offset: 0, index: 2)

draw1.drawPrimitives(
    type: .triangle,
    vertexStart: 0,
    vertexCount: 3
)

draw1.endEncoding()

// Pass 2: UINT64 engine resolves requests.

var bridgeCount: UInt32 = 64

let resolve = bridgeCommand.makeComputeCommandEncoder()!

resolve.setComputePipelineState(pipeline)
resolve.setBuffer(bridgeInitial, offset: 0, index: 0)
resolve.setBuffer(bridgeOffsets, offset: 0, index: 1)
resolve.setBuffer(bridgeOperations, offset: 0, index: 2)
resolve.setBuffer(bridgeOld, offset: 0, index: 3)
resolve.setBuffer(bridgeResults, offset: 0, index: 4)
resolve.setBytes(&bridgeCount, length: 4, index: 5)

resolve.dispatchThreads(
    MTLSize(width: 64, height: 1, depth: 1),
    threadsPerThreadgroup:
        MTLSize(width: 32, height: 1, depth: 1)
)

resolve.endEncoding()

// Pass 3: Fragment Shader consumes results.

let draw2 = bridgeCommand.makeRenderCommandEncoder(
    descriptor: bridgePass()
)!

draw2.setRenderPipelineState(renderVerifier)
draw2.setFragmentBuffer(bridgeTickets, offset: 0, index: 0)
draw2.setFragmentBuffer(bridgeOld, offset: 0, index: 1)
draw2.setFragmentBuffer(bridgeResults, offset: 0, index: 2)

draw2.drawPrimitives(
    type: .triangle,
    vertexStart: 0,
    vertexCount: 3
)

draw2.endEncoding()

// Read back the rendered image.

let copy = bridgeCommand.makeBlitCommandEncoder()!

copy.copy(
    from: bridgeTarget,
    sourceSlice: 0,
    sourceLevel: 0,
    sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
    sourceSize: MTLSize(width: 64, height: 64, depth: 1),
    to: bridgeReadback,
    destinationOffset: 0,
    destinationBytesPerRow: 256,
    destinationBytesPerImage: 16384
)

copy.endEncoding()

bridgeCommand.commit()
bridgeCommand.waitUntilCompleted()

precondition(
    bridgeCommand.status == .completed,
    "Graphics bridge command failed"
)

let pixels = bridgeReadback.contents()
    .bindMemory(to: UInt8.self, capacity: 16384)

var green = 0

for i in 0..<4096 {
    if pixels[i * 4] == 0
        && pixels[i * 4 + 1] == 255
        && pixels[i * 4 + 2] == 0
        && pixels[i * 4 + 3] == 255 {
        green += 1
    }
}

let counts = bridgeCounters.contents()
    .bindMemory(to: UInt32.self, capacity: 64)

for i in 0..<64 {
    precondition(counts[i] == 64)
}

let slots = bridgeTickets.contents()
    .bindMemory(to: UInt32.self, capacity: 4096)

var uniqueSlots = Set<UInt32>()

for i in 0..<4096 {
    precondition(slots[i] < 4096)
    precondition(uniqueSlots.insert(slots[i]).inserted)
}

print("===== WAVE 13.4 GRAPHICS BRIDGE =====")
print("Fragment operations:", 4096)
print("Unique tickets:", uniqueSlots.count)
print("Correct pixels:", green, "/ 4096")
print("Incorrect pixels:", 4096 - green)
print("Command buffers:", 1)
print("Intermediate CPU waits:", 0)

print("Total GPU ms:",
    (bridgeCommand.gpuEndTime
     - bridgeCommand.gpuStartTime) * 1000
)

precondition(green == 4096)

print("===== GRAPHICS BRIDGE VALIDATION PASS =====")

