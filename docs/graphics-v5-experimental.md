# Graphics V5 — post-merge experimental profiles

[English README](../README.md) · [Italiano](../README.it.md)

## English

The experimental branch builds the complete Graphics Wave 12 runtime on the pinned VIctory source. Setup records the published patch, optional memory telemetry, disabled BVH pipeline cleanup and the ordered retirement queue in the build manifest. `--retirement-baseline` keeps Wave 12's FIFO queue for local comparisons. The launcher checks the Wave 12 patch hash against the manifest. Shader and pipeline caches stay in the profile's existing `cache` directory. Only the runtime goes in the new `bin-wave12` directory. If the pinned source cannot be fetched from GitHub, `--source-repo` accepts an existing authorized local checkout that contains the pinned commit. `--offline` additionally requires the cached Rust dependencies.

From a clean updated checkout, follow the [standard tutorial](graphics-v5-tutorial.md). To build and check the experimental runtime:

```bash
bash Setup.command --macos-perf
bash Play.command --macos-perf --check
bash Play.command --macos-perf
```

To return to the existing baseline, use `bash Play.command --check` and `bash Play.command` without the flag. Keep existing baseline files. Both profiles should be tested sequentially, not at the same time in the same bottle.

### Experimental `--macos-perf` runtime options (Waves 1–12)

The `--macos-perf` profile enables `VICTORY_ALIAS_HOLES=1`, `VICTORY_RELAY=1`, `VICTORY_RDNA_FLOAT=15`, and `VICTORY_EARLY_TEXTURES_MS=6` (keeping `VICTORY_THIN_THREADS=10`) alongside the multi-threaded `VICTORY_THIN=1` recording, UMA/D3D12 optimizations (zero-copy `ID3D12Device10::CreateCommittedResource3` castable aliases, selective Enhanced Barrier filtering, exact lazy `sync_heaps` gating & post-`SYNC_DONE` cleanup, and batched scene-cut texture uploads), Wave 9 `victory-shader` optimizations (dynamic `GS_ALLOC_REQ` `setMeshOutputCounts`, static empty-BVH no-hit fold, per-barrier UAV reachability, hardware f16 wave sums, FP16 bit-pack constant folding, and Darwin float lowering), Wave 10 stall-elimination fixes (16 ms Darwin first-frame pipeline wait with repeat-frame `timed_out`/`slow` skip, non-screen guard for `mesh`/`amplification` stages, dynamic world-active `VICTORY_PIPELINE_WORLD_WORKERS=2` throttling while preserving full 12-worker boot prewarm, fixed `resource::let_go_idle()` sweep with large-UMA `<70%` early return, lock-split & per-bucket pooled `texback` + `list::read_back` buffers with batched `COPY_SOURCE` barriers, and Darwin `VICTORY_INDIRECT_CARD_BUDGET=0` default avoiding D3DMetal 4.0b3 `WriteBufferImmediate` no-op accumulation), Wave 11 upscaling/presentation improvements, and Wave 12 texture-sharpness & open-world CPU optimizations in `docs/graphics-v5-macos-perf.patch`:

- **Native Apple MetalFX 4 Temporal upscaling (`VICTORY_FFX_METALFX=1`)**: bridges the title's FidelityFX Super Resolution hook to Apple's `nvngx-on-metalfx.dll` / `libd3dshared.dylib` Wine bridge when using a GPTK 4 overlay created with `scripts/setup-gptk-overlay.sh`, with clean automatic fallback to the title's built-in TAA2U when D3DMetal 4 or the `nvngx` bridge is unavailable.
- **Base-plane-only FidelityFX RCAS sharpening (`VICTORY_PRESENT_SHARP=0.0..1.0`)**: optional contrast-adaptive sharpening in the present pass applied strictly to the base game plane and never to the UI overlay plane.
- **Aspect-preserving presentation**: letterboxed/pillarboxed present viewport and scissor preserving the source `16:9` aspect ratio on non-16:9 Mac displays (such as 16:10 MacBook panels and ultrawide monitors) instead of stretching.
- **Series X / FFX scale & unwind-safe MIP LOD bias clamp (`VICTORY_MIP_BIAS_MIN`)**: clean byte-checked upscaler selection, FFX render-scale override, and automatic `>= -2.0` global texture MIP LOD bias clamping at render scales `< 0.50` (preventing pre-upscale moiré/shimmer at aggressive 4K scales while preserving PE `.pdata` unwind bounds).
- **Wave 12 open-world CPU & descriptor cuts**: adaptive `sync_heaps` parallel chunking (`sync_chunk`), word-wise `DynamicSlots` bitset + per-list 128-slot bump slab + `release_dynamic_batch`, `TwinSlot::SameAsMain` raw-buffer reuse + 1-call `commit_null` null-template copy, batched `retire_resources`, active `Batch::refresh_ahead` in-place shadow skipping, placed-UAV view mirroring (`0` unmirrored warnings), and 2×2 box-filtered / `VICTORY_CAPTURE_FULLRES` diagnostics PNG capture.

Waves 10–12 make no changes to `victory-shader` or `shader_cache.rs`, so existing Wave 9/10/11 `-macos-perf` shader/PSO caches remain valid without recompilation; upgrading from the baseline profile compiles its own isolated cache on first launch without touching the baseline profile's cache. By default, `--macos-perf` honors the title's own 30 FPS `SetFrameIntervalX` pacing; to test an uncapped or custom frame cap with `--macos-perf`, pass `VICTORY_FPS_LIMIT=0` (uncapped) or `VICTORY_FPS_LIMIT=60`:

```bash
VICTORY_FPS_LIMIT=0 bash Play.command --macos-perf
```

Opt-in Wave 11 quality presets (all imply `--macos-perf` and stay isolated in the `-macos-perf` state directory; requires a GPTK 4 overlay with `nvngx-on-metalfx.dll` for MetalFX 4, otherwise falls back to TAA2U):

```bash
# Recommended quality preset: Series X, 2560x1440, render 50% (1280x720), MetalFX 4, RCAS 0.2, texture 85%
bash Play.command --quality-1440p --check
bash Play.command --quality-1440p

# Sharp 1080p preset: Series S, 1920x1080, render 67%, MetalFX 4, RCAS 0.35, texture 70%
bash Play.command --sharp-30

# 4K preset: Series X, 3840x2160, render 40% (1536x864), MetalFX 4, RCAS 0.2, texture 85%
bash Play.command --quality-4k
bash Play.command --quality-4k --render-scale 0.5
```

Individual opt-in overrides (`--console`, `--resolution`, `--render-scale`, `--texture-budget`, `--metalfx`, `--sharp`) can be combined with `--macos-perf` or after any preset above. Running `bash Play.command` without `--macos-perf` keeps the standard baseline profile completely unchanged.

### D3DMetal backend

The launcher detects the selected D3DMetal version. Version 3 activates the compatibility profile, disabling primitive-varying mesh features and Metal 4; this may reduce visual correctness. Unknown versions retain the previous default and are not proof of compatibility.

Optional GPTK overlay, after setting up the standard runtime (the output parent directory must exist):

```bash
bash scripts/setup-gptk-overlay.sh --gptk-lib "/absolute/path/to/gptk/redist/lib"
bash Play.command --check
```

Use a legally obtained Apple toolkit. The helper creates a new symlink overlay without editing CrossOver.app; it refuses existing destinations. When `nvngx-on-metalfx.dll` is present in the supplied GPTK 4 directory, the helper also creates `nvngx.dll` and `nvngx.so` symlinks inside the overlay (without mutating the source GPTK folder) so `--macos-perf` presets can use native MetalFX 4 Temporal upscaling. The launcher automatically discovers the default sibling overlay when present. To force the stock backend, unset any explicit overlay path and run:

```bash
unset GRAPHICS_V5_GPTK_CX_ROOT
GRAPHICS_V5_USE_STOCK_D3DM=1 bash Play.command --check
```

Use the same environment for an actual launch. A custom overlay is selected by setting `GRAPHICS_V5_GPTK_CX_ROOT` to its absolute path. A successful `--check` checks configuration, not GPU execution. Compare baseline and experimental profiles on the same backend, scene, cache condition and texture budget before attributing FPS changes. On M1 Max, `bash Play.command --m1-max` selects Series S, 720p output, 50% render scale and MetalFX 4 when available. On a configured CrossOver 26.3 installation, `bash Play.command --fast-start` uses FastWine, defaults to MSync on and unlocks the title frame cap. It uses `fastwine-26.3/bin/wineserver` under the profile state or the explicit `--fast-server` path. The measured 720p TAA2U configuration is `bash Play.command --fast-start --m1-max --metalfx 0`. See the [local dock benchmark](graphics-wave12-launcher-m1-max.md).

## Italiano

Nel ramo sperimentale, `--macos-perf` installa la Wave 12 completa e verifica nel manifest l'hash della patch pubblicata. Il runtime va in `bin-wave12` e la cache del profilo resta in `cache`. Sul M1 Max il builder BVH è spento, le sue pipeline non vengono preparate e i passaggi di fallback restano operativi. `--memory-telemetry` abilita i contatori opzionali.

Dopo aver aggiornato il checkout e seguito il [tutorial italiano](graphics-v5-tutorial.it.md), usa:

```bash
bash Setup.command --macos-perf
bash Play.command --macos-perf --check
bash Play.command --macos-perf
```

Per tornare alla baseline, avvia senza `--macos-perf`. Non usare contemporaneamente i due profili nella stessa bottle. Il profilo `--macos-perf` (Waves 1–12) attiva anche `VICTORY_ALIAS_HOLES=1`, `VICTORY_RELAY=1`, `VICTORY_RDNA_FLOAT=15` e `VICTORY_EARLY_TEXTURES_MS=6` (con `VICTORY_THIN_THREADS=10`) insieme alle ottimizzazioni GPU/shader e `sync_heaps` di Wave 9, ai fix anti-stallo di Wave 10 (attesa pipeline Darwin 16 ms con skip `timed_out`/`slow`, throttling dinamico `VICTORY_PIPELINE_WORLD_WORKERS=2` in gioco, sweep texture `let_go_idle` corretto, readback `texback` con pool per-bucket e barriere raggruppate, e `VICTORY_INDIRECT_CARD_BUDGET=0` predefinito su Darwin), alle novità grafiche di Wave 11 (upscaling nativo Apple MetalFX 4 Temporal via `VICTORY_FFX_METALFX=1` e bridge `nvngx.dll`/`nvngx.so` creato da `scripts/setup-gptk-overlay.sh` senza modificare i file sorgente GPTK, sharpening RCAS opzionale `VICTORY_PRESENT_SHARP` solo sul piano di gioco e mai sull'interfaccia, presentazione con letterbox/pillarbox che preserva il rapporto d'aspetto `16:9` su schermi non-16:9, e preset opzionali `--quality-1440p`, `--sharp-30`, `--quality-4k` con override `--console`, `--resolution`, `--render-scale`, `--texture-budget`, `--metalfx`, `--sharp`), e alle ottimizzazioni open-world di Wave 12 (clamp unwind-safe `VICTORY_MIP_BIAS_MIN` `>= -2.0` a scala `< 0.5`, chunking parallelo `sync_heaps`, bitset `DynamicSlots` con bump slab per-lista e rilascio in batch, riutilizzo `TwinSlot::SameAsMain` + `commit_null`, skip shadow in-place in `refresh_ahead`, mirroring UAV e cattura PNG box-filtered; le Wave 10–12 non invalidano le cache shader/PSO di Wave 9/10/11, mentre dal profilo baseline la cache del profilo `-macos-perf` viene generata in modo isolato al primo avvio) e rispetta per impostazione predefinita il limite di 30 FPS del titolo; è possibile impostare un limite opzionale tramite `VICTORY_FPS_LIMIT=0` (sbloccato) o `VICTORY_FPS_LIMIT=60` (es. `VICTORY_FPS_LIMIT=0 bash Play.command --macos-perf`). D3DMetal 3 attiva un profilo compatibile che disabilita Metal 4 e alcune funzionalità mesh, con possibili effetti grafici. L'overlay GPTK è facoltativo e non modifica CrossOver.app: dopo il setup standard, esegui il comando indicato sopra con il percorso assoluto del toolkit ottenuto legalmente. La cartella padre deve esistere e la destinazione deve essere nuova. L'overlay predefinito viene rilevato automaticamente; per tornare al backend integrato, rimuovi la variabile esplicita e usa `GRAPHICS_V5_USE_STOCK_D3DM=1` come nell'esempio inglese. `--check` non verifica il gameplay. Confronta i profili a parità di backend, scena, cache e budget texture; nessun nuovo incremento FPS è ancora dimostrato.

Per riprodurre le impostazioni del test a 720p con TAA2U, usa `bash Play.command --fast-start --m1-max --metalfx 0`. Il profilo usa Series S, scala interna al 50% e texture al 70%. Il controllo `--check` verifica la configurazione prima di avviare. [Misure locali su M1 Max](graphics-wave12-launcher-m1-max.md).
