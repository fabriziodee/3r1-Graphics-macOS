# Graphics V5 — post-merge experimental profiles

[English README](../README.md) · [Italiano](../README.it.md)

## English

The experimental branch builds the complete Graphics Wave 12 runtime on the pinned VIctory source. Setup records the published patch, optional memory telemetry, disabled BVH pipeline cleanup and the ordered retirement queue in the build manifest. `--retirement-baseline` keeps Wave 12's FIFO queue for local comparisons. The launcher checks the Wave 12 patch hash against the manifest. Shader and pipeline caches stay in the profile's existing `cache` directory. Only the runtime goes in the new `bin-wave12` directory.

From a clean updated checkout, follow the [standard tutorial](graphics-v5-tutorial.md). To build and check the experimental runtime:

```bash
bash Setup.command --macos-perf
bash Play.command --macos-perf --check
bash Play.command --macos-perf
```

To return to the existing baseline, use `bash Play.command --check` and `bash Play.command` without the flag. Keep existing baseline files. Both profiles should be tested sequentially, not at the same time in the same bottle.

### D3DMetal backend

The launcher detects the selected D3DMetal version. Version 3 activates the compatibility profile, disabling primitive-varying mesh features and Metal 4; this may reduce visual correctness. Unknown versions retain the previous default and are not proof of compatibility.

Optional GPTK overlay, after setting up the standard runtime (the output parent directory must exist):

```bash
bash scripts/setup-gptk-overlay.sh --gptk-lib "/absolute/path/to/gptk/redist/lib"
bash Play.command --check
```

Use a legally obtained Apple toolkit. The helper creates a new symlink overlay without editing CrossOver.app; it refuses existing destinations. The launcher automatically discovers the default sibling overlay when present. To force the stock backend, unset any explicit overlay path and run:

```bash
unset GRAPHICS_V5_GPTK_CX_ROOT
GRAPHICS_V5_USE_STOCK_D3DM=1 bash Play.command --check
```

Use the same environment for an actual launch. A custom overlay is selected by setting `GRAPHICS_V5_GPTK_CX_ROOT` to its absolute path. A successful `--check` checks configuration, not GPU execution. Compare baseline and experimental profiles on the same backend, scene, cache condition and texture budget before attributing FPS changes. On M1 Max, `bash Play.command --m1-max` selects Series S, 720p output, 50% render scale and MetalFX 4 when available. On a configured CrossOver 26.3 installation, `bash Play.command --fast-start` uses FastWine, defaults to MSync on and unlocks the title frame cap. It uses `fastwine-26.3/bin/wineserver` under the profile state or the explicit `--fast-server` path. For M1 Max measurements, see the [local dock benchmark](graphics-wave12-launcher-m1-max.md).

## Italiano

Nel ramo sperimentale, `--macos-perf` installa la Wave 12 completa e verifica nel manifest l'hash della patch pubblicata. Il runtime va in `bin-wave12` e la cache del profilo resta in `cache`. Sul M1 Max il builder BVH è spento, le sue pipeline non vengono preparate e i passaggi di fallback restano operativi. `--memory-telemetry` abilita i contatori opzionali.

Dopo aver aggiornato il checkout e seguito il [tutorial italiano](graphics-v5-tutorial.it.md), usa:

```bash
bash Setup.command --macos-perf
bash Play.command --macos-perf --check
bash Play.command --macos-perf
```

Per tornare alla baseline, avvia senza `--macos-perf`. Non usare contemporaneamente i due profili nella stessa bottle. D3DMetal 3 attiva un profilo compatibile che disabilita Metal 4 e alcune funzionalità mesh, con possibili effetti grafici. L'overlay GPTK è facoltativo e non modifica CrossOver.app: dopo il setup standard, esegui il comando indicato sopra con il percorso assoluto del toolkit ottenuto legalmente. La cartella padre deve esistere e la destinazione deve essere nuova. L'overlay predefinito viene rilevato automaticamente; per tornare al backend integrato, rimuovi la variabile esplicita e usa `GRAPHICS_V5_USE_STOCK_D3DM=1` come nell'esempio inglese. `--check` non verifica il gameplay. Su M1 Max, `bash Play.command --m1-max` seleziona Series S, uscita 720p, scala del 50% e MetalFX 4 quando disponibile. Con CrossOver 26.3 configurato, `bash Play.command --fast-start` seleziona FastWine, imposta MSync attivo e sblocca il limite dei frame del titolo per impostazione predefinita. Il wineserver va in `fastwine-26.3/bin/wineserver` nella cartella del profilo o può essere indicato con `--fast-server`. I risultati sono nel [benchmark al molo](graphics-wave12-launcher-m1-max.md).
