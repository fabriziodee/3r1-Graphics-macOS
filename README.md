# 3r1 Graphics macOS

**Experimental Apple Silicon compatibility and performance research — Graphics V5 + Waves 7–12, VIctory-first, D3DMetal-first.**

[Italiano](README.it.md) · [English tutorial](docs/graphics-v5-tutorial.md) · [Tutorial italiano](docs/graphics-v5-tutorial.it.md) · [Roadmap](ROADMAP.md) · [Progress](PROGRESS.md) · [CI](https://github.com/fabriziodee/3r1-Graphics-macOS/actions)

## Overview

3r1 Graphics macOS (formerly Leonida-macOS) is an independent compatibility and performance research project for an authorized compatible Xbox Series copy of GTA VI through VIctory, CrossOver and D3DMetal on Apple Silicon. It is not a native macOS port or an official release. No proprietary game data, executables or keys are distributed.

The Wave 12 lab recorded 10.49 accepted DXGI presents per second over 78.94 s at the dock on M1 Max, at 720p with TAA2U and the standard ambient probe grid. [Local configuration and A/B results](docs/graphics-wave12-launcher-m1-max.md).

## V10.24.1 recovery on M1 Max

The isolated profile booted to the dock scene. Separate CPU and Metal captures are available as summarized evidence. The 30 FPS gameplay milestone remains open. [Recovery and profiling checkpoint](docs/graphics-v10-24-1-m1-max-2026-12-02.md).

## Latest local research — Graphics V10.13 (2 December 2026)

- **V9.5:** visible story scene on M1 Max, 32 GB, using the original temporal path at 50% render scale.
- **FSR 4.1.2 ARM64 INT8-SIMD:** three synthetic IPC frames validated; mean of the two warm frames 6.902 ms. Not integrated into gameplay.
- **V10.12:** five GPU operation traces and 2,781 captured diagnostic targets; candidate temporal compute shader and color/depth/motion bindings identified.
- **V10.13:** targeted raw resource capture proposed, awaiting compilation and runtime validation. The original upscaler remains the fallback.
- **Performance:** a diagnostic sample reported 6.2 FPS; sustained 30 real FPS on M1 Max remains unverified. M5 Pro contributor benchmarks below are separate.

[Detailed V10 research checkpoint, evidence and limitations](docs/graphics-v10-temporal-checkpoint-2026-12-02.md). These are local development milestones, not features shipped by the public setup script.

## Latest progress — Waves 7–12 (2 December 2026)

The opt-in experimental `--macos-perf` profile includes merged [Waves 7–8 (#36)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/36), [Wave 9 (#38)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/38), [Wave 10 (#39)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/39), and [Wave 11 (#41)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/41), plus Wave 12 open-world CPU & texture-sharpness optimizations. The standard Graphics V5 profile remains separate.

| Optimization | Reported result |
| --- | --- |
| Wave 6 | 22.8 median FPS; 23.9 sustained cell FPS |
| Waves 7–8 | 30.25 median FPS over 240 s; 31.8 sustained cell FPS |
| Wave 9 | 32.95–34.1 sustained cell FPS; 39.2 peak at scale 0.4 |
| AliasCopy operations | 78 → 0 per frame |
| Median GPU busy time | 30.25 → 28.30 ms |
| Metal PSO cache | 604 → 468 MB |
| Wave 10 (stall elimination) | 41.3 settled FPS (1080p @ 0.5); cold-compile floor 1.7–2.2 → 11.2 FPS (1,142 pipelines); `let_go_idle` 55.6 → 0.0 ms; `texback` 202.7 → 2.2 ms med |
| Wave 11 (MetalFX 4 + RCAS + 16:9) | `--sharp-30` (`1286×723 → 1080p`): 35.9 settled / 40.3 peak FPS; `--quality-4k` (`3840×2160`): 25.7 settled / 31.4 peak FPS; added `--quality-1440p` (`1280×720 → 1440p`) |
| Wave 12 (MIP clamp + CPU prep) | Unwind-safe MIP LOD bias clamp `>= -2.0` (scale `< 0.5`), 0 placed-UAV warnings; `sync_heaps` 11.8–13.9 → 3.7–6.3 ms; dynamic-slot contention 27–53 → 0.3–0.4 ms; `--quality-1440p` +47.7% FPS / -21.7% prep, `--sharp-30` +27.6% FPS / -30.4% prep (80 s uncontended runs) |

Contributor-reported benchmarks by Yomariano on M5 Pro, 64 GB, CrossOver 26.3 and D3DMetal 4.0b3 (Waves 6–10 at 1920×1080 / 0.5 scale except the 0.4 peak; Waves 11–12 across `--sharp-30`, `--quality-1440p`, and `--quality-4k` with Apple MetalFX 4 Temporal and base-only RCAS). These are not local M1 Max results or proof of complete gameplay. Wave 9 changes shader translation with dedicated fingerprints (do not assume pre-Wave-9 cache compatibility); Waves 10–12 make zero `victory-shader` or `shader_cache.rs` changes and preserve Wave 9 `-macos-perf` caches. CI and synthetic tests are not substitutes for GPU validation.

### Key contributors

- [Yomariano](https://github.com/yomariano): GPTK/D3DMetal overlay (#33), Rosetta/CPU/UMA optimizations (#34), descriptor caching and GPU synchronization (#36), zero-copy aliases, dynamic mesh shaders, heap synchronization, texture uploads and optional GPU profiler (#38), compile/sweep/readback stall elimination & Darwin indirect-budget fix (#39), native Apple MetalFX 4 Temporal, base-only RCAS, aspect-preserving present & presets (#41), and Wave 12 MIP bias clamping & open-world descriptor/prep optimizations. [Wave 9 report](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22#issuecomment-7322492458).
- [Pumpinator](https://github.com/Pumpinator): CrossOver launcher fix (#29), build manifests and reproducibility (#32), M6 32 GB benchmarks, MSync, memory pressure, fence and GPU restart diagnostics. Reported an approximately 30-minute freeze-free run with MSync disabled and water/boat physics recovery through texture readback on an external runtime. [MSync test](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22#issuecomment-7301175406) · [Water test](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22#issuecomment-7312435448). His direct Metal benchmark concerns an external fork, not a feature merged here.

[Experimental profiles guide](docs/graphics-v5-experimental.md) · [Performance discussion #22](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22)

## Gameplay checkpoint — 29 November 2026

The local MacBook Pro M1 Max (32 GB) trial reached the boat scene. The operator reported visible water and reflections again.

![Graphics V5 boat scene, waves and reflections](docs/screenshots/graphics-v5-boat.jpg)

| Metric | Local result |
| --- | --- |
| Longest world telemetry span | 29 min 44 s |
| Median FPS over that span | 7.2 |
| Five-minute window | 8.0 median FPS |
| Best sample | 9.8 FPS |
| Alternate 55% texture budget | 6.7 median FPS over 6 min 28 s |

Samples use a draw-call threshold to exclude menu and loading telemetry; they do not prove continuous input or session-wide stability. A temporary drop to 1.7 FPS was observed. Independent reproduction, complete visual correctness and sustained stability remain open. [Measurements and patches](docs/graphics-v5-checkpoint.md).

## Launcher maintenance — 1 December 2026

The current `main` branch includes [PR #29](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/29), which corrects the CrossOver `--cx-app` runtime path by using the Wine `Z:` drive. It also adds a game-free mocked-Wine regression test. This is a launcher compatibility fix, not a new gameplay benchmark.

For an existing clean checkout, use `git pull --ff-only` to update the launcher and documentation. Merged additions: [D3DMetal 3 compatibility (#30)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/30), [build manifests (#32)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/32), [GPTK overlay (#33)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/33), [optional Rosetta/CPU/UMA patches (#34)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/34), [runtime checkpoints (#26)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/26) and [optional hybrid storage (#24)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/24). Post-merge corrections reconcile backend selection and isolate the experimental build. Subsequent contributor benchmarks are summarized above; they do not establish a new local validation. [Experimental profiles guide](docs/graphics-v5-experimental.md).

## Requirements and quick start

- Apple Silicon Mac, Rosetta, Xcode Command Line Tools, Homebrew, Rustup and MinGW-w64.
- CrossOver 26.3 reference configuration with a 64-bit Windows 10 bottle and D3DMetal.
- Authorized compatible local game installation and official Windows x64 DXC DLLs.

Read the [complete step-by-step English tutorial](docs/graphics-v5-tutorial.md) first:

```bash
git clone https://github.com/fabriziodee/3r1-Graphics-macOS.git
cd 3r1-Graphics-macOS
bash Setup.command
bash Play.command --check
bash Play.command
```

Setup builds the runtime and saves your paths. Use Play.command for subsequent sessions. Game files remain in their original location; cache and logs stay local. FastWine is optional.

## Graphics V5 architecture and profile

| Component | Configuration |
| --- | --- |
| Runtime | VIctory, pinned upstream revision, two Graphics V5 patches |
| Backend | CrossOver / D3DMetal / Rosetta AVX |
| Console profile | Series S |
| Output / render scale | 1920×1080 / 50% |
| Texture budget | 70% default; 55% comparison |
| Optimizations | ZeroCopy, grouped copies, mesh-shader and XOR water texture recovery |
| FastWine | Optional RBTree wineserver patch for CrossOver 26.3 |

The profile uses VIctory upscaling; internal MetalFX is disabled. Setup records local hashes that are checked before launch. [Source patches and technical validation](docs/graphics-v5-checkpoint.md).

## Roadmap

- Make story entry reproducible with correct rendering and responsive controls.
- Reach 60 consecutive minutes of story gameplay at ≥8 median real presentation FPS, without crashes or loss of control.
- Compare texture budgets, memory pressure, swap, frame times and FastWine.
- Independently validate the 10, 15, 20 and 30 FPS sustained targets; 60 FPS remains aspirational.
- Reproduce on a second Apple Silicon Mac and validate audio, saves and transitions.

[Full roadmap](ROADMAP.md) · [Progress and historical evidence](PROGRESS.md)

## Related research: Native Metal

[3r1 Native Metal](https://github.com/fabriziodee/3r1-Native-Metal) is a separate ARM64 Metal research project. Graphics V5 remains the VIctory / CrossOver / D3DMetal reference path. The Native Metal checkpoints and performance results are not Graphics V5 release features.

## Documentation and project history

| Resource | Link |
| --- | --- |
| Installation and troubleshooting | [English](docs/graphics-v5-tutorial.md) / [Italiano](docs/graphics-v5-tutorial.it.md) |
| Graphics V5 checkpoint | [Measurements, patches and limitations](docs/graphics-v5-checkpoint.md) |
| Runtime build manifest and reproducibility | [Opt-in check, English](docs/graphics-v5-reproducible-build.md) |
| Leonida project history | [Archived original README](README.leonida-archive.md) |
| Smoke tests and contributions | [VIctory tests](docs/victory-macos.md) / [Contributing](CONTRIBUTING.md) |
| Upstream and credits | [Upstream README](README.upstream.md) |
| Issues and CI | [Issues](https://github.com/fabriziodee/3r1-Graphics-macOS/issues) / [Actions](https://github.com/fabriziodee/3r1-Graphics-macOS/actions) |

Historical M1/M4 synthetic results, GPU experiments and earlier checkpoints are preserved in the archive and PROGRESS.md. They do not establish complete game compatibility. Older status statements do not supersede the Graphics V5 checkpoint.

## Help wanted

Apple Silicon testers are welcome: report chip, RAM, macOS/CrossOver versions, backend, revision, profile, cache state, duration, scene, real FPS and frame times. Report menu and gameplay separately. Share sanitized logs and original synthetic fixtures only. [Performance testing issue #22](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22).

## Credits and license

Thanks to the Leonida and VIctory contributors, including the [pinned VIctory upstream revision](https://github.com/Ahmet-Dedeler/VIctory/commit/d28238f9da092b4d6a851de01ff5191cfaf295c1), and to the Wine, CrossOver and DirectX Shader Compiler projects. Third-party components retain their respective licenses. This project is not affiliated with Rockstar Games or CodeWeavers.

[GPL-3.0](LICENSE) · [Original upstream credits](README.upstream.md#credits)
