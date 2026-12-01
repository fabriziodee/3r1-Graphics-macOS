# 3r1 Graphics macOS

**Experimental Apple Silicon compatibility and performance research — Graphics V5, VIctory-first, D3DMetal-first.**

[Italiano](README.it.md) · [English tutorial](docs/graphics-v5-tutorial.md) · [Tutorial italiano](docs/graphics-v5-tutorial.it.md) · [Roadmap](ROADMAP.md) · [Progress](PROGRESS.md) · [CI](https://github.com/fabriziodee/3r1-Graphics-macOS/actions)

## Overview

3r1 Graphics macOS (formerly Leonida-macOS) is an independent compatibility and performance research project for an authorized compatible Xbox Series copy of GTA VI through VIctory, CrossOver and D3DMetal on Apple Silicon. It is not a native macOS port or an official release. No proprietary game data, executables or keys are distributed.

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

For an existing clean checkout, use `git pull --ff-only` to update the launcher and documentation. Merged additions: [D3DMetal 3 compatibility (#30)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/30), [build manifests (#32)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/32), [GPTK overlay (#33)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/33), [optional Rosetta/CPU/UMA patches (#34)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/34), [runtime checkpoints (#26)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/26) and [optional hybrid storage (#24)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/24). Post-merge corrections reconcile backend selection and isolate the experimental build. The new options do not establish a new gameplay benchmark. [Experimental profiles guide](docs/graphics-v5-experimental.md).

[PR #36 — Waves 7–8](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/36) is merged as an opt-in experimental profile. The contributor reports 30.25 median FPS and 31.8 sustained FPS in a selected scene on 64 GB Apple Silicon; local M1 Max reproduction and post-merge CI remain unverified.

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
