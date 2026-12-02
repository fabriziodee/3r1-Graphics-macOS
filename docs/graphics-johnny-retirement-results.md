# Rilascio differito delle risorse Graphics D3DMetal

Verifica locale del 2 dicembre 2026 su Apple M1 Max, macOS 27.3 e CrossOver 26.3 con D3DMetal 3.0. Worktree `research/johnny-graphics-memory` da `23e4e643f`. VIctory è ancorato a `d28238f9da092b4d6a851de01ff5191cfaf295c1`. Analisi, patch e test assistiti da IA.

## Confronto con Johnny

- Nella patch di Johnny (`202b39903c00ea0db95b3b3c8a8490e11fdae7fb`, checksum verificato), `descriptor/metal.rs` conta gli slot che usano una vista tipizzata. L'ultimo slot rimuove la vista dalla cache. `metal/memory.rs` differisce il rilascio degli handle in funzione dei pin delle liste e del completamento GPU. La riduzione della crescita di memoria riportata dal fork riguarda il suo backend Metal nativo.
- In Graphics, `descriptor/host.rs` mantiene un riferimento COM per slot e passa il precedente a `host::retire_resource`. `resource.rs` passa le copie host delle texture e le eventuali gemelle colore a `host::retire`. Entrambe le funzioni usano la stessa coda basata sulle submission.
- `machalias.rs` gestisce separatamente i buffer riservati in attesa di `UpdateTileMappings`, usando la fence della coda di mapping. La patch interviene esclusivamente sulla coda di `host.rs`.

## Modifica

I thread possono leggere il numero di submission e poi acquisire il lock della coda in ordine diverso. In precedenza `bury` scorreva la coda fino al primo oggetto ancora in attesa. Se quell'oggetto precedeva risorse già rilasciabili, queste restavano trattenute. La patch raggruppa gli oggetti per numero di submission e rimuove tutti quelli entro la soglia già in uso. Il calcolo del numero di submission, il margine predefinito di 64, il rilascio immediato in modalità a ritardo zero e i punti di chiamata restano quelli esistenti. I riferimenti rimossi sono rilasciati fuori dal lock.

`Setup.command --macos-perf` applica `docs/graphics-johnny-retirement.patch` come ultimo passo della serie quando costruisce un nuovo runtime. Per una prova con il launcher serve un nuovo `GRAPHICS_V5_HOME`, dato che Setup riusa i binari già presenti. Le build qui sotto sono state preparate in copie temporanee, senza installare runtime o usare file di gioco.

## Risultati

| Verifica | Esito |
| --- | --- |
| Applicazione della patch | PASS con la serie del laboratorio e con la serie Wave 10 ricostruita da `d28238f`. Il file host prima della modifica in Wave 10 coincide byte per byte con quello dei sorgenti locali della build. |
| Build release offline `victory`, target `x86_64-pc-windows-gnu`, Rust 1.98.1 | PASS per il laboratorio e Wave 10. |
| Rust nativo, coda delle risorse | 2 PASS. Due oggetti accodati per la submission 20 diventano rilasciabili al completamento 84, mentre il primo accodato per la 80 aspetta fino a 144. Coperto anche il limite inclusivo con ritardo zero. |
| Test del launcher | 8 PASS (`test_play_command_args.py` e `test_macos_perf_patches.py`). Il test del profilo prestazioni falliva anche prima della patch perché preparava solo la cartella del profilo base. Corretto il fixture. |
| Probe D3D12 sintetico in CrossOver | PASS. AVX2, Shader Model 6.6 e lettura di ritorno di 16 pixel RGBA verificati. |
| `victory.exe alias-check` da Wave 10 | PASS. Memoria condivisa verificata con otto passaggi per direzione, incluso il caso con pagine sparse. |
| `VICTORY_ALIAS_CHECK_TILES=1` | PASS. Mapping delle tile e verifica bidirezionale completati nella build Wave 10. |
| Test Windows di `victory-gpu` sotto CrossOver | 3 PASS riportati da libtest. I due test della coda sono sempre eseguiti. Il test di upload della texture ha un ritorno anticipato se manca il dispositivo, quindi la verifica GPU positiva viene dal probe e da `alias-check`. |

Nessuna sessione di gioco o misurazione di FPS e consumo di memoria in gioco. `main` resta a `23e4e643f`. Recovery-V10.24.1 è rimasto fuori dalle prove e `SERIAL_COMPUTE=0` non è stato attivato.

## Note aggiuntive inoltrate dall'autore

I risultati qui sotto provengono dal fork Metal nativo. Sono riferimenti per il lavoro su Graphics D3DMetal.

| Intervento o pista | Risultato riportato e rilevanza per Graphics |
| --- | --- |
| Blocco all'avvio Wine | Le note citano `ea0972a`. Nel bundle il cambiamento corrispondente è `e7733a6`, che interroga le lettere di unità singolarmente. Candidato per Graphics se il blocco all'avvio è riproducibile. |
| Stabilizzazione della luce ambientale | Le note citano `deefaeb`. Nel bundle il cambiamento corrispondente è `1b3f23d`, che imposta `VICTORY_AMBIENT_SETTLE=250,0` nel launcher del fork. L'autore riporta una deviazione standard della luminanza da 24 a 4,5 durante 90 secondi di movimento della telecamera al chiuso. L'adattamento richiederebbe il pass ambientale di Graphics. |
| Diagnostica e collo di bottiglia CPU | Il fork tiene attivi i riepiloghi di stutter, tempi dei frame e memoria. L'autore stima circa 11 ms per frame sul thread principale, tra descrittori, upload e gestione della coda, oltre al carico del gioco sotto Rosetta. Prima di attribuire lo stesso collo di bottiglia a Graphics servono misure sul suo runtime. |
| Memoria | `TYPED_RECLAIM` ha ridotto la crescita riportata da circa 0,4 a 0,1 GB/min. Circa metà della crescita residua è attribuita all'heap Rust. `FREE_TARGETS`, `FREE_STALE` e `XMEM_SECTION_CAP` non hanno mostrato vantaggi nel report. Graphics ha un adattamento del rilascio differito e una telemetria opzionale per il proprio confronto A/B. |
| Upload, pipeline e sincronizzazione | Il guadagno riportato per gli upload, 0,5–1 FPS, rientra nella variabilità tra prove. Encoder, converter, threading e sincronizzazione non hanno dato vantaggi o sono risultati più lenti. Pipeline asincrone e budget compute erano facoltativi. |
| MetalFX, geometria e shader | MetalFX temporale ha prodotto timeout GPU sotto Rosetta. Il report indica che la sola interpolazione dei frame ha funzionato nel fork. La sfocatura ai bordi delle tile della profondità di campo resta aperta. |
| Compute concorrente | `SERIAL_COMPUTE=0` appartiene al fork di base e ha prodotto una schermata bianca. Qualsiasi ricerca sul compute concorrente richiede di identificare gli accessi UAV in conflitto e verificare le dipendenze tra pass. |
| Controllo del fork | Il microbenchmark `split-fence-bench.m` fa fallire `cargo xtask policy` nel fork, secondo il report. |

Gli hash `ea0972a` e `deefaeb` non sono presenti nel bundle ricevuto. La corrispondenza nella tabella si basa sul contenuto dei cambiamenti, senza equiparare le revisioni.
