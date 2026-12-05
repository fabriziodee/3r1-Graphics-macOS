# MetalBridge Wave 16.8 — Execution Core

Tracking issue: #53.

Experimental ARM64 Metal compute execution component.

## Prior physical M1 Max measurements

- Wave 16.4: 2.00x submission benchmark.
- Wave 16.5.1: 3.50x / 2.10x independent workload.
- Wave 16.6: 3.62x / 3.06x dependent workload.
- Wave 16.7: 1.13x / 1.14x / 0.997x UMA workload.

These are synthetic measurements, not gameplay FPS.

## Execution policies

- Reference: batch 1, staged input.
- Low latency: batch 8, selective shared input.
- Throughput: batch 32, selective shared input.

Direct input is experimental and limited to compatible
tracked shared buffers up to 8 MiB on unified memory.

The executor uses tracked resources, ordered command
submission, synchronous completion and explicit fallback.

## Validation scope

Four policy checks and twelve physical GPU integration
cases, with full CPU-reference output validation.

The component is independent of external runtimes.
It is not a D3DMetal replacement or a complete graphics
translation backend.

No proprietary binaries or game data are distributed.
No new gameplay FPS claim is made.

AI-assisted implementation and validation design.
