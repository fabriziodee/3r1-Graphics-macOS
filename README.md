<h1 align="center">3r1 MetalBridge</h1>

<p align="center"><strong>Graphics compatibility and performance engineering on Apple Silicon</strong><br>
Apple Silicon · CrossOver · D3DMetal</p>

<p align="center">
  <a href="#requirements-and-quick-start"><img src="https://img.shields.io/badge/Platform-Apple%20Silicon-374151?style=flat-square" alt="Platform: Apple Silicon"></a>
  <a href="docs/graphics-wave14.md"><img src="https://img.shields.io/badge/Experimental-Wave%2014.1-2563eb?style=flat-square" alt="Experimental profile: Wave 14.1"></a>
  <a href="ROADMAP.md"><img src="https://img.shields.io/badge/Status-Experimental-b45309?style=flat-square" alt="Status: Experimental"></a>
</p>
<p align="center">
<a href="https://github.com/fabriziodee/3r1-MetalBridge/actions/workflows/ci.yml"><img src="https://github.com/fabriziodee/3r1-MetalBridge/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a> <a href="https://github.com/fabriziodee/3r1-MetalBridge/actions/workflows/no-game-data.yml"><img src="https://github.com/fabriziodee/3r1-MetalBridge/actions/workflows/no-game-data.yml/badge.svg?branch=main" alt="No Game Data"></a> <a href="https://github.com/fabriziodee/3r1-MetalBridge/stargazers"><img src="https://img.shields.io/github/stars/fabriziodee/3r1-MetalBridge?style=flat-square&color=64748b" alt="GitHub stars"></a>
</p>

<p align="center"><a href="README.it.md">Italiano</a> · <a href="docs/graphics-v5-tutorial.md">English guide</a> · <a href="docs/graphics-v5-tutorial.it.md">Guida IT</a> · <a href="PROGRESS.md">Progress</a> · <a href="ROADMAP.md">Roadmap</a> · <a href="https://github.com/fabriziodee/3r1-MetalBridge/actions">CI</a></p>
<p align="center">Companion project: <a href="https://github.com/fabriziodee/3r1-Native-Metal">Native Metal</a> · <a href="SECURITY.md">Security</a></p>

> [!IMPORTANT]
> **Anti-piracy policy.** This project is dedicated to lawful interoperability and graphics engineering research.
>
> We do not support piracy. No game files, executables, extracted assets, keys or unauthorized downloads will ever be distributed here. Users must provide their own legally obtained and authorized copy.
>
> See our [Security Policy](SECURITY.md).

## Overview

3r1 MetalBridge is an independent compatibility and performance research project for an authorized compatible Xbox Series copy of GTA VI on Apple Silicon, using a pinned upstream runtime with CrossOver and D3DMetal (see architecture and credits below). It is not a native macOS port or an official release. No proprietary game data, executables or keys are distributed.

## Public update — 4 December 2026

[PR #43](https://github.com/fabriziodee/3r1-MetalBridge/pull/43) by Yomariano is merged. It adds opt-in runtime texture and RAGE 9 MUV material overrides under the isolated performance profile, plus a procedural skin example. The contributor reports 16/16 Rust and 11/11 Python skin tests and live M5 Pro validation; no new FPS benchmark is claimed. The default Graphics V5 path is unchanged. See [experimental profiles](docs/graphics-v5-experimental.md).

[Wave 13 / PR #44](https://github.com/fabriziodee/3r1-MetalBridge/pull/44) was merged into `main` on 4 December. It adds an isolated opt-in profile for GPU synchronization, descriptor lifetime and upload completion correctness. Wave 14.1 is also present in `main` as an experimental profile, with texture scheduling and budget guards, optional adaptive streaming and alias notifications, fence error handling, and pipeline collection/prewarm. Physical GPU correctness, stability and performance gains remain unverified. See the [Wave 14.1 guide](docs/graphics-wave14.md).

On the [Wave 13 merge commit](https://github.com/fabriziodee/3r1-MetalBridge/commit/1880ff26042ae84484efa01c6ed3c8393f3ad510), [CI](https://github.com/fabriziodee/3r1-MetalBridge/actions/runs/47274356941) and [No Game Data](https://github.com/fabriziodee/3r1-MetalBridge/actions/runs/47274356987) passed; [Runtime](https://github.com/fabriziodee/3r1-MetalBridge/actions/runs/47274356964) was cancelled. Hosted checks are separate from physical GPU measurements.

## Local Wave 14.1 HD validation — 4 December 2026

On a physical M1 Max (32 GB), the consolidated Wave 14.1 profile launched and rendered an interactive outdoor scene at 1920×1080 output, 67% render scale, TAA2U and RCAS 0.20. Operator screenshots show 7–8 host FPS, 121.8–153.0 ms/frame, 4,792–7,931 draws/frame and 13.0–13.4 GB reported memory, with session uptime reaching 5:55. Blocky shadows and multicolour artifacts remain. This is not a sustained 30 FPS result or a controlled performance comparison. See [Wave 14.1 evidence and limitations](docs/graphics-wave14.md).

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

The opt-in experimental `--macos-perf` profile includes merged [Waves 7–8 (#36)](https://github.com/fabriziodee/3r1-MetalBridge/pull/36), [Wave 9 (#38)](https://github.com/fabriziodee/3r1-MetalBridge/pull/38), [Wave 10 (#39)](https://github.com/fabriziodee/3r1-MetalBridge/pull/39), and [Wave 11 (#41)](https://github.com/fabriziodee/3r1-MetalBridge/pull/41), plus Wave 12 open-world CPU & texture-sharpness optimizations. The standard Graphics V5 profile remains separate.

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

- [Yomariano](https://github.com/yomariano): GPTK/D3DMetal overlay (#33), Rosetta/CPU/UMA optimizations (#34), descriptor caching and GPU synchronization (#36), zero-copy aliases, dynamic mesh shaders, heap synchronization, texture uploads and optional GPU profiler (#38), compile/sweep/readback stall elimination & Darwin indirect-budget fix (#39), native Apple MetalFX 4 Temporal, base-only RCAS, aspect-preserving present & presets (#41), and Wave 12 MIP bias clamping & open-world descriptor/prep optimizations. [Wave 9 report](https://github.com/fabriziodee/3r1-MetalBridge/issues/22#issuecomment-7322492458).
- [Pumpinator](https://github.com/Pumpinator): CrossOver launcher fix (#29), build manifests and reproducibility (#32), M6 32 GB benchmarks, MSync, memory pressure, fence and GPU restart diagnostics. Reported an approximately 30-minute freeze-free run with MSync disabled and water/boat physics recovery through texture readback on an external runtime. [MSync test](https://github.com/fabriziodee/3r1-MetalBridge/issues/22#issuecomment-7301175406) · [Water test](https://github.com/fabriziodee/3r1-MetalBridge/issues/22#issuecomment-7312435448). His direct Metal benchmark concerns an external fork, not a feature merged here.

[Experimental profiles guide](docs/graphics-v5-experimental.md) · [Performance discussion #22](https://github.com/fabriziodee/3r1-MetalBridge/issues/22)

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

The current `main` branch includes [PR #29](https://github.com/fabriziodee/3r1-MetalBridge/pull/29), which corrects the CrossOver `--cx-app` runtime path by using the Wine `Z:` drive. It also adds a game-free mocked-Wine regression test. This is a launcher compatibility fix, not a new gameplay benchmark.

For an existing clean checkout, use `git pull --ff-only` to update the launcher and documentation. Merged additions: [D3DMetal 3 compatibility (#30)](https://github.com/fabriziodee/3r1-MetalBridge/pull/30), [build manifests (#32)](https://github.com/fabriziodee/3r1-MetalBridge/pull/32), [GPTK overlay (#33)](https://github.com/fabriziodee/3r1-MetalBridge/pull/33), [optional Rosetta/CPU/UMA patches (#34)](https://github.com/fabriziodee/3r1-MetalBridge/pull/34), [runtime checkpoints (#26)](https://github.com/fabriziodee/3r1-MetalBridge/pull/26) and [optional hybrid storage (#24)](https://github.com/fabriziodee/3r1-MetalBridge/pull/24). Post-merge corrections reconcile backend selection and isolate the experimental build. Subsequent contributor benchmarks are summarized above; they do not establish a new local validation. [Experimental profiles guide](docs/graphics-v5-experimental.md).

## Requirements and quick start

- Apple Silicon Mac, Rosetta, Xcode Command Line Tools, Homebrew, Rustup and MinGW-w64.
- CrossOver 26.3 reference configuration with a 64-bit Windows 10 bottle and D3DMetal.
- Authorized compatible local game installation and official Windows x64 DXC DLLs.

Read the [complete step-by-step English tutorial](docs/graphics-v5-tutorial.md) first:

```bash
git clone https://github.com/fabriziodee/3r1-MetalBridge.git
cd 3r1-MetalBridge
bash Setup.command
bash Play.command --check
bash Play.command
```

Setup builds the runtime and saves your paths. Use Play.command for subsequent sessions. Game files remain in their original location; cache and logs stay local. FastWine is optional.

Use `--require-gptk4` with Setup.command to save the GPTK 4 requirement for later launches. The same option works with Play.command for a single run. The launcher checks the selected D3DMetal version and required library files. `Play.command --wave13 --require-gptk4 --check` also reports whether FastWine is configured.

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
- Investigate descriptor synchronization, bounded texture residency, compute scheduling and command batching through independently validated, source-traceable changes. These are research directions, not shipped features.

[Full roadmap](ROADMAP.md) · [Progress and historical evidence](PROGRESS.md)

## Related research: Native Metal

[3r1 Native Metal](https://github.com/fabriziodee/3r1-Native-Metal) is a separate ARM64 Metal research project. Graphics V5 remains the VIctory / CrossOver / D3DMetal reference path. The Native Metal checkpoints and performance results are not Graphics V5 release features.

## Documentation and project history

| Resource | Link |
| --- | --- |
| Installation and troubleshooting | [English](docs/graphics-v5-tutorial.md) / [Italiano](docs/graphics-v5-tutorial.it.md) |
| Graphics V5 checkpoint | [Measurements, patches and limitations](docs/graphics-v5-checkpoint.md) |
| Runtime build manifest and reproducibility | [Opt-in check, English](docs/graphics-v5-reproducible-build.md) |
| Project history | [Archived original README](README.leonida-archive.md) |
| Smoke tests and contributions | [Runtime smoke tests](docs/victory-macos.md) / [Contributing](CONTRIBUTING.md) |
| Upstream and credits | [Upstream README](README.upstream.md) |
| Issues and CI | [Issues](https://github.com/fabriziodee/3r1-MetalBridge/issues) / [Actions](https://github.com/fabriziodee/3r1-MetalBridge/actions) |

Historical M1/M4 synthetic results, GPU experiments and earlier checkpoints are preserved in the archive and PROGRESS.md. They do not establish complete game compatibility. Older status statements do not supersede the Graphics V5 checkpoint.

## Help wanted

Apple Silicon testers are welcome: report chip, RAM, macOS/CrossOver versions, backend, revision, profile, cache state, duration, scene, real FPS and frame times. Report menu and gameplay separately. Share sanitized logs and original synthetic fixtures only. [Performance testing issue #22](https://github.com/fabriziodee/3r1-MetalBridge/issues/22).

## Credits and license

Thanks to the Leonida and VIctory contributors, including the [pinned VIctory upstream revision](https://github.com/Ahmet-Dedeler/VIctory/commit/d28238f9da092b4d6a851de01ff5191cfaf295c1), and to the Wine, CrossOver and DirectX Shader Compiler projects. Third-party components retain their respective licenses. This project is not affiliated with Rockstar Games or CodeWeavers.

[GPL-3.0](LICENSE) · [Original upstream credits](README.upstream.md#credits)

## Wave 13 — merged experimental correctness profile

An isolated opt-in profile addresses tile-fence error handling, presentation descriptor ownership and upload completion. See the [Wave 13 validation plan](docs/graphics-v5-wave13-correctness.md). The profile is merged but full runtime and physical GPU validation remain open; Wave 12 remains available.

## Wave 14.1 — experimental macOS profile

Use `Setup.command --wave14` and `Play.command --wave14` to build and use the isolated profile. See the [Wave 14.1 guide](docs/graphics-wave14.md) for pipeline prewarm, optional GPU changes and validation status.
