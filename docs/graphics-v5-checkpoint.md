# Graphics V5 checkpoint · 29 November 2026

Graphics V5 is the current local VIctory/D3DMetal candidate on the MacBook Pro M1 Max (32 GB). The operator reached the boat scene and reported that the water, reflections and boat were visible again compared with the Graphics V6 trial. The logs record repeated world rendering and presentations. Visual correctness across the story, sustained performance and independent reproduction remain open.

## Source changes

The reference is [Ahmet-Dedeler/VIctory at `d28238f9`](https://github.com/Ahmet-Dedeler/VIctory/commit/d28238f9da092b4d6a851de01ff5191cfaf295c1). The local candidate adds two GPL-3.0 source patches to that revision.

- [Graphics V4 changes carried into V5](graphics-v5-v4-base.patch) compact ordinary mesh-shader outputs and remap the paired pixel shader. Recovery requires preserved bindings, a packed mesh within the existing D3DMetal limit and successful host pipeline creation. The tested logs each recorded 11 successful recoveries and four cases where exact packing was insufficient. The patch also adds diagnostics for unmapped unordered texture views and unimplemented pipeline calls.
- [Graphics V5 XOR texture recovery](graphics-v5-xor-water-recovery.patch) adds pipe-specific addressing and tile/detile copies for the 256×256, single-sample, single-mip `R32_FLOAT` water height map. The resource path requires 64 KiB alignment and chooses the Series S or Series X pipe configuration. The synthetic texture test checks both mappings with padded rows and a round trip. The scope is limited to this layout.

Apply the patches in the order above from the root of the pinned VIctory checkout. The Windows x64 GNU release executable in the local build output matched the executable selected by both Graphics V5 launchers, with SHA-256 `f42baee5345335da82823f19f6ebba51a9d6a9dce47c3c789b96666c09144387`. The patches are a checkpoint against VIctory and are applied in that source tree.

## Local measurements

The launcher used CrossOver/FastWine 26.3, D3DMetal with Metal 4 enabled, Rosetta AVX, a 1920×1080 output at 50% render scale, VIctory upscaling, ZeroCopy aliases and existing caches. Internal MetalFX was disabled and pipeline recording was off at launch. The second profile changed the texture budget from 70% to 55% with the same executable.

| Texture budget | World telemetry span | Samples | Median FPS | Median frame time | Best sample |
| --- | ---: | ---: | ---: | ---: | ---: |
| 70%, first trial | 9 min 22 s | 97 | 6.7 | 150.2 ms | 8.9 FPS |
| 70%, longer trial | 29 min 44 s | 322 | 7.2 | 139.2 ms | 9.8 FPS |
| 55%, initial trial | 6 min 28 s | 67 | 6.7 | 149.8 ms | 8.6 FPS |

World samples are the runtime's periodic FPS reports with at least 1,000 draws per frame, used as a proxy to exclude menu and loading telemetry. The span is the elapsed time between the first and last qualifying samples. These are medians of reported intervals and do not establish uninterrupted input or a per-frame percentile. The longer run reached an 8.0 FPS median over one five-minute segment. Around minute 26, a ten-sample window fell to 1.7 FPS / 583.75 ms median, then recovered to roughly 6 FPS near the end. The local profile at the slowdown reported about 23 GB effective process memory, 1.61 GB system swap in use, about 27,000 command lists per frame and zero pipeline compilation wait in the sampled window. The underlying cause remains open. Each recorded trial ended with a runtime suspension marker. The 55% trial is too short to establish a stability improvement.

## Verification and next run

The two patches apply cleanly to the pinned revision. With Rust 1.98.1 on macOS, 42 formats tests and 215 shader tests passed, with eight tests ignored. The Windows x64 GNU `cargo check` passed for the VIctory application. The native macOS GPU crate fails to compile with the same platform-gating errors on the unpatched base and the candidate. Compiling the Windows GPU crate's test target also hits the same three pre-existing test-code errors on both revisions, so the Windows-only resource test remains unexecuted. These checks were AI-assisted.

The 60-minute acceptance run remains open. Use a repeatable story route with visible world rendering and responsive controls. Record gameplay start/end, real presentation FPS and frame-time percentiles, early and late performance, memory and swap, and any stalls, crashes or rendering regressions. Compare 70% and 55% with the same route, build and cache state before selecting a texture budget. The full [roadmap](../ROADMAP.md) tracks the 8, 10, 15, 20 and 30 FPS gates.
