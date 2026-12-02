# Graphics V10 — temporal integration research checkpoint

**2 December 2026 · Local M1 Max (32 GB) · VIctory / CrossOver / D3DMetal 4.0b3**

This records local research, not a released V10 runtime. The public Graphics V5 and merged Waves 7–9 profiles remain separate. No game data, captured textures, proprietary shaders, executables or keys are included.

## Verified local milestones

| Checkpoint | Observed result |
| --- | --- |
| V9.5 | Story scene visible, operator confirmed; original title temporal path (type 6), 50% render scale |
| V10.6 / V10.11.1 | Experimental FFX route: audio, input and menus work, but the 3D scene is black; not a playable replacement |
| V10.10.4 | ARM64 FSR 4.1.2 INT8-SIMD hook and shared-file-descriptor IPC worker validated on three synthetic frames |
| V10.12.1 | Diagnostic run with original temporal configuration: five operation traces, 2,781 PNG targets reported by subsequent inventory |
| V10.12.2–4 | Offline analysis of existing traces identified a temporal compute candidate and downstream fullscreen passes |
| V10.13 | Proposed targeted raw-capture patch; compilation and execution not yet confirmed |

The two warm synthetic IPC frames took 6.73 and 7.07 ms (reported mean 6.902 ms); the first frame took about 2.06 s including initialization. These are isolated transport/inference timings, not in-game FPS, proof of image quality or zero-copy integration.

## Observed render dependency candidates

Input geometry: 960×540; final output: 1920×1080. The stable title path bypasses the experimental FFX adapter. The candidate compute shader `df11dcd012cd7382` exposes the following descriptor bindings:

| Resource candidate | Binding | DXGI format |
| --- | --- | --- |
| Color | SRV s1+56 | 10 (RGBA16_FLOAT) |
| Depth | SRV s1+32 | 19 (R32G8X24_TYPELESS) |
| Motion | SRV s1+80 | 34 (RG16_FLOAT) |
| Exposure candidate | SRV s1+72 | 2 (RGBA32_FLOAT, 1×1) |
| Temporal result candidate | UAV s1+160 | 10 (RGBA16_FLOAT, 960×540) |

Other bound inputs and outputs may be history or auxiliary resources; their semantics remain unverified. Pixel shader `7c649c422f6208e4` reads a candidate result and writes RGB10A2 at 960×540. Fullscreen pixel shader `4f4ec7b16673362f` (vertex `0309a446e1a48352`) reads RGB10A2 at 960×540 and writes RGBA8 at 1920×1080, observed in three of five traces. The recorded resource dependencies do not prove GPU execution order or identify all writers. No fixed runtime addresses should be embedded.

## Performance and limitations

A late diagnostic telemetry sample reported 6.2 FPS / 162.2 ms per frame, 28.8 ms preparation, 11.0 ms reported GPU interval, 6,866 draws/frame, 254 dropped draws without a host pipeline, and 12,600 texture entries waiting. The timing categories can overlap; this is one sample under diagnostics, not a comparable sustained benchmark. The local 30 real FPS goal (33.3 ms/frame) remains open. Contributor M5 Pro results in the main README are separate measurements.

## Next implementation gates

- Keep V9.5 and its working upscaler as fallback; isolate experimental binaries and integrity manifests.
- Compile and validate V10.13 shadow capture; resolve dynamic bindings and capture only selected resources. Preserve original output.
- Verify resource lifetime and actual pre-dispatch contents: present-time readback can capture overwritten resources. Establish GPU synchronization and execution order.
- Decode depth planes, motion units/direction, jitter, pre-exposure, reset, and history semantics; no guessed metadata or synthetic substitutes for live inputs.
- Validate a real-frame ARM64 FSR result in shadow mode; preserve tone mapping, HUD, history and original fallback before replacing any output.
- Compare controlled gameplay routes with diagnostics disabled; profile command preparation, missing pipelines, residency and texture streaming independently of upscaling.

## Riepilogo italiano

La V9.5 resta il riferimento locale con scena visibile. Il percorso FFX sperimentale V10.6/V10.11.1 mostra menu e audio ma non la scena 3D. FSR 4.1.2 ARM64 INT8-SIMD è stato validato separatamente su tre frame sintetici tramite IPC; la media dei due frame a caldo è 6,902 ms. La diagnostica V10.12 ha prodotto cinque tracce e 2.781 PNG; lo shader compute candidato `df11dcd012cd7382` espone colore, profondità e motion, ma semantica, ordine GPU e metadati temporali devono ancora essere verificati. La V10.13 è una proposta di acquisizione raw mirata, non ancora compilata o validata. FSR4 non è ancora integrato nel gameplay; 30 FPS reali su M1 Max restano l'obiettivo. Il progetto Native Metal UMA è separato e non è modificato da questo checkpoint.
