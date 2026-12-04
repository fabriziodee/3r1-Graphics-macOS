# Wave 13 — GPU correctness candidate

**Status:** the public five-patch chain applies to the pinned VIctory source. Its Rust build, GPU validation and gameplay performance remain open. A different local Wave 13 build is recorded below. Based on Yomariano's merged Wave 12 and #43, repository revision `46c6740204f5fc93bde6bcf309a5d9e31b46da4e`. The existing four-patch chain and default launcher are unchanged.

## Changes

- Deferred tile mapping Signal and GPU queue Wait errors stop before submission; no raw queue-pointer cache as a substitute for synchronization. CPU/eager paths require a completed fence, and device removal is not completion. Error handling deliberately aborts the process rather than unwinding GPU-owned resources. This is a conservative safety gate, not graceful recovery.
- Presentation uses one private two-slot descriptor heap per recording, retained by the existing command-list ownership path. This removes unguarded cyclic reuse; a fence-owned pool is a future optimization. Allocation overhead may increase.
- The opt-in RGBA8 upload verifies successful Signal, event wait and a completed non-removed fence before releasing upload resources. Failure after submission aborts. The new bounded CPU waits use 30 seconds; the original eager tile wait remains 5 seconds.

## Isolated profile

Use `bash Setup.command --wave13 --require-gptk4` with the same authorized local inputs as the normal setup, then `bash Play.command --wave13 --check`. The saved GPTK requirement rejects D3DMetal 3, unknown versions and missing libraries before launch. The usual performance flags can be combined with `--wave13`. State, build, binaries and caches live under the separate `-macos-perf-wave13` suffix. No existing caches, binaries, or saves are deleted or copied. The selected CrossOver bottle is still shared unless you explicitly select a separate bottle at setup; do not run both profiles in that bottle concurrently. For 32 GB start with Series S, 1080p, 0.5 render scale and texture budget 55 or 70; keep skin overrides off. Avoid assuming MetalFX availability from a launcher banner.

## Local M1 Max checkpoint

The local build log records a Windows x64 release build in 56.70 s with 11 warnings. Its executable SHA-256 is `8a632cf8765b690c79de79039a833dfef2ffa839b306f22372fe368c58c34de0`. Applying the four public patches to the pinned VIctory source and then applying the following two local patches, in order, reconstructed the checked-out build source with no source differences:

| Local patch | SHA-256 |
| --- | --- |
| `graphics-wave12-local-baseline.patch` | `f28f4be2122901830ddba659945e10c5230b1f05a4e185971953eab4626723ec` |
| `graphics-wave13-local-integration.patch` | `a40713f026a9f75ee8e0f0e67a0d5748d61118505c4a183b63a47370b23ce18d` |

The local baseline contains memory telemetry and a retirement queue. It also removes the #43 texture override and changes descriptor synchronization, staging and shadow tracking. The local Wave 13 patch omits the RGBA8 upload guard because its target function is absent. Those local patches remain outside the public setup chain pending focused integration and GPU validation. The verification reconstructed the source and checked the existing executable hash. Binary reproducibility, visual correctness and gameplay FPS still need measurement.

### December 4 M1 Max measurements

CrossOver 26.3, D3DMetal 4.0b3 and FastWine rebuilt from the CodeWeavers 26.3.0 source and the pinned VIctory RBTree patch. The game used Series S, 1920 × 1080 source output, 0.50 render scale, 70% texture budget, TAA2U and an uncapped Present interval. The patched wineserver started in the same Wine prefix as the title. The shared socket was verified on the host.

Nine telemetry windows exceeded 1,000 draws per frame. Their median was 8.0 host presents/s (5.4–8.7 range) and 124.3 ms per present (115.3–186.4 ms range). The median preparation time was 16.6 ms per present. The median dropped draw count for missing host pipelines was 1,337 per frame. These windows were interleaved with low-draw loading and menu windows. They provide a pipeline correctness target. Continuous input, unique game frames, visual parity and a matched benchmark remain open.

## Required gates

1. Apply the complete five-patch chain against the pinned upstream, compile Windows Rust runtime and run targeted GPU tests on a real Apple Silicon host.
2. Exercise fence error and device removal paths in a synthetic harness; verify no premature resource release, and stress descriptor allocation/reuse with delayed GPU work and multiple lists.
3. Check BVH no-hit, mesh counts, UAV barriers and shader outputs against independent references. No ray tracing correction or full visual equivalence is claimed.
4. Compare matched gameplay scenes, cold and warm cache runs, real presentation FPS, frame-time percentiles, memory pressure/wired memory, and crashes. Require reproducible visual output and 30 sustained FPS before claiming the milestone.
5. Add a fence-owned descriptor pool only after proof of lifetime and benchmark benefit.

The public regression tests verify exact patch postimage context, profile isolation, and apply/reverse on sparse reconstructed source fixtures. They do not compile Rust, prove upstream chain applicability or run GPU code. No game inputs or binaries are included.
