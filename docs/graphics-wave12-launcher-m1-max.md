# Graphics Wave 12 su M1 Max

Prove offline del 2 dicembre 2026 su MacBook Pro M1 Max da 32 GB, macOS 27.3, CrossOver 26.3 e D3DMetal 4.0 beta 3. Prove e analisi assistite da IA.

## Launcher e profilo senza ray tracing

Il launcher `--macos-perf` usa il runtime VIctory `d28238f9da092b4d6a851de01ff5191cfaf295c1` con la Wave 12 integrale dal merge `9f4357a6eaae14681811e083baf58168c1c37dd0`. La patch ha blob Git `46b2e8bbfffae88199761e6cb28a7df9634ac37c` e SHA-256 `e86033bbf22e1c620435d6979ac5661b12e393d3f118c27dfd3855dabe901cb2`. Il launcher verifica l'hash della patch nel manifest e l'integrità dei file installati. La build release è stata installata in `bin-wave12` con una copia delle cache e del salvataggio, nella bottle di laboratorio. [PR #42](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/42)

Il launcher forza D3DMetal e imposta `VICTORY_BVH_BUILDER=0` e `VICTORY_BVH_NO_HIT=1`. I passaggi di riflessione e illuminazione di fallback restano operativi. La patch evita di accodare le pipeline host del builder BVH disattivato. La telemetria di memoria resta opt-in. La coda di rilascio ordinata è stata adattata al rilascio in batch della Wave 12 usando lo stesso lock per batch.

L'eseguibile installato ha SHA-256 `df4c1eaa19d3b57a74847a226ffb90ac471492d93d680791cb1a15a93e8296af`. La build di misura parte dagli stessi sorgenti e aggiunge il contatore DXGI, due catture di controllo e la verifica dello slot. I controlli rapidi includono launcher, overlay, manifest, strumenti di riproducibilità e coda di rilascio. Il controllo dei file di gioco nel repository è passato.

## FPS reali con Jason al molo

Le due prove usano Series S, MetalFX Temporal, budget texture 70%, cadenza richiesta dal gioco, frame generation disattivata e copie indipendenti delle stesse cache calde e del salvataggio `SARC0015`. Ho contato i `Present` con esito `S_OK` in intervalli completi con almeno 5.000 draw per tentativo, fra due catture di controllo, escludendo 1,5 s ai due margini. La misura riguarda le presentazioni accettate da DXGI.

| Uscita e risoluzione interna | Present accettati | Durata | FPS aggregati | Draw mediani |
| --- | ---: | ---: | ---: | ---: |
| 1920×1080 con 672×378 interni | 53/53 | 9,302 s | 5,70 | 5.824,5 |
| 1280×720 con 640×360 interni | 59/59 | 9,817 s | 6,01 | 5.875 |

Le quattro catture mostrano Jason allo stesso parapetto. Il confronto dello sfondo a 320×180 mostra uno scarto di un pixel in orizzontale fra le due uscite e uno scarto nullo all'interno di ciascuna coppia. La prova a 720p riduce il numero di pixel in uscita del 56% e quello dei pixel interni del 9%. Anche la politica del bias MIP può variare con la scala. L'aumento osservato è di 0,31 FPS e le finestre di misura sono brevi. Il run a 720p viene dopo quello a 1080p. L'obiettivo di 30 FPS resta aperto.

`./Play.command --m1-max` seleziona il 720p con MetalFX 4 quando disponibile. Il clamp degli argomenti indiretti resta a griglia fissa. In ciascun avvio sono state omesse 53 preparazioni di pipeline BVH. Il dato quantifica il lavoro evitato. Il risparmio di memoria residente resta da misurare.

## Tempo di ingresso in free roam

Cronometro dal primo messaggio del runtime. La prima scena 3D è il primo intervallo con almeno 100 draw per tentativo, il free roam è il primo intervallo con almeno 5.000 draw e almeno un `Present` accettato. Le catture successive confermano il molo.

| Prova | Prima lettura di SARC0015 | Prima scena 3D | Primo intervallo di free roam |
| --- | ---: | ---: | ---: |
| Wave 12 precedente a 1080p | 28,2 s | 132,7 s | 201,1 s |
| Runtime aggiornato a 1080p | 24,4 s | 151,3 s | 217,1 s |
| Runtime aggiornato a 720p | 23,3 s | 129,2 s | 199,6 s |

Nella prova a 1080p il rallentamento si concentra fra la prima lettura del salvataggio e la prima scena 3D. L'intervallo dalla prima scena 3D al free roam resta circa 66–70 s. I contatori periodici registrano 3.029 e 3.057 shader letti dalla cache, rispettivamente, e zero cache miss durante l'avvio. Il singolo confronto a 720p mostra un ingresso 17,5 s prima rispetto al 1080p aggiornato. Il tempo osservato a 720p è vicino alla prova Wave 12 precedente. Resta da isolare la causa del ritardo.

## Verifica delle modifiche di Pumpinator

La PR #29 è presente nel ramo. Ho verificato la quotatura del percorso `Z:` con il test del launcher e ho avviato il runtime installato fino al molo usando quel percorso. La PR #32 è presente. Ho verificato l'emissione del manifest con i sette hash della catena effettivamente installata e ho eseguito i test degli strumenti di riproducibilità. [PR #29](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/29) · [PR #32](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/32)

Ho eseguito il launcher a 1080p con `WINEMSYNC=0` dopo aver fermato il precedente server della sola bottle di laboratorio. Il nuovo wineserver ha confermato il valore nell'ambiente. Il runtime installato è arrivato con Jason al molo dopo 195,8 s al primo campione di free roam, misurati dal primo log con il contatore periodico della release. Dal primo campione di free roam ho osservato 185,3 s con 35 campioni, nessun blocco e nessun timeout o riavvio GPU registrato. Questa prova di stabilità non ha una controprova MSync attivo di pari durata. [Misura di Pumpinator](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22#issuecomment-7301175406)

Il nostro runtime abilita di default gli stessi quattro tipi di texture di `VICTORY_TEXTURE_BACK=1`. I log del test dal launcher confermano che i readback sono stati completati in Storia. La missione con la barca citata da Pumpinator riguarda un altro runtime e non è stata riprodotta da questo salvataggio. [Prova di Pumpinator sull'acqua](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22#issuecomment-7312435448)

## Memoria unificata e cadenza al molo

Secondo A/B a 720p con MetalFX, stesso eseguibile, stesse cache iniziali e telemetria di memoria attiva. Ho alternato prima 55%, poi 70%. Le quattro catture mostrano la stessa inquadratura del molo, con allineamento nullo dello sfondo a 320×180. Ho contato i `Present` accettati nel tratto interno alla coppia di catture. I campioni di memoria coprono l'intera finestra fotografata.

| Budget texture | Present accettati | Durata | FPS aggregati | Working set Wine mediano | Uso DXGI mediano | Draw mediani |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 55% | 58/58 | 8,565 s | 6,77 | 13,37 GiB | 12,80 GiB | 5.635,5 |
| 70% | 57/57 | 8,614 s | 6,62 | 12,99 GiB | 12,95 GiB | 6.026,5 |

Nelle finestre la memoria macOS disponibile oscilla fra il 22% e il 25%; lo swap è di 0–0,25 MiB. I segmenti DXGI riportano gli stessi valori sul Mac e non vengono sommati. La telemetria ha rilevato 9.278–12.458 riferimenti in attesa con 0 già rilasciabili nei cinque campioni. I riferimenti non equivalgono a risorse distinte e non forniscono il numero di byte. Ho mantenuto il margine di rilascio di 64 submission.

Il 55% abbassa l'uso DXGI di circa 0,15 GiB, con working set e RSS più alti nei campioni. I draw mediani differiscono del 6,5%. Il confronto non dimostra una riduzione netta di memoria unificata o un aumento ripetibile degli FPS, quindi il profilo resta al 70%. I campioni sono troppo brevi per stimare la crescita della memoria nel tempo.

## Replica del preset di Yomariano e percorso di presentazione Wave 10

Il riferimento a 40 FPS si trova in due prove distinte su M5 Pro con 64 GB. La Wave 10 riporta 41,3 FPS mediani nei campioni a regime senza pipeline in costruzione. La Wave 11 riporta un picco di 40,3 FPS con `--sharp-30`. Nella PR della Wave 12, lo stesso preset riporta 19,9 FPS mediani in 80 secondi e `--quality-1440p` riporta 22,3 FPS mediani. [Wave 10](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/39) · [Tabella Wave 11](https://github.com/fabriziodee/3r1-Graphics-macOS) · [Wave 12](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/42)

Ho provato la catena pubblicata di quattro patch Wave 12 con il contatore DXGI e le catture di controllo. Entrambe le prove usano Series S, cache calde, FastWine 26.3 e `WINEMSYNC=1`, verificato sul nuovo wineserver della bottle isolata. Il limite del titolo è aperto con `VICTORY_FPS_LIMIT=0`. La configurazione di presentazione Wave 10 riusa il runtime Wave 12 con l'upscaler interno a 1080p e scala 0,50. `--sharp-30` usa MetalFX Temporal, scala 0,67 e RCAS 0,35. Frame generation e percorso BVH attivo sono esclusi da entrambi i run.

| Configurazione | FPS al molo | Present accettati nel tratto verificato | Mediana su ~80 s | FPS aggregati su ~80 s | Ingresso in free roam |
| --- | ---: | ---: | ---: | ---: | ---: |
| `--sharp-30` / MetalFX | 7,57 | 58/58 | 7,58 | 7,58 | 83,0 s |
| Presentazione Wave 10 / TAA2U | 9,06 | 49/49 | 8,80 | 8,86 | 80,9 s |

Le catture confermano il molo e l'allineamento dello sfondo a 320×180. La finestra lunga include 602 presentazioni in 79,39 s per MetalFX e 707 in 79,78 s per TAA2U. Sono inclusi solo gli intervalli completi con almeno 1.000 draw. I draw mediani su queste finestre sono 5.721,5 e 6.060. I profili differiscono per scala interna, sharpen e upscaler, e i run sono sequenziali. Il TAA2U è stato più veloce in questo confronto. La scena esatta e il carico dei benchmark di Yomariano, oltre al diverso hardware, limitano l'attribuzione del divario.

FastWine è stato preparato nella cartella locale del profilo con i dati NLS della stessa versione CrossOver. `./Play.command --fast-start` applica la configurazione TAA2U a 1080p e scala 0,50, attiva FastWine e usa per impostazione predefinita MSync attivo e limite FPS aperto. L'ingresso in free roam del profilo è stato più rapido nelle prove. FastWine, sincronizzazione e limite FPS sono cambiati insieme rispetto alle sessioni da circa 200 s.

Sul binario installato, il test di `./Play.command --fast-start` ha raggiunto il molo e confermato MSync attivo, limite aperto e 53 pipeline del builder BVH omesse. Il contatore di produzione ha riportato 9,1 FPS mediani in quattro campioni su 16,1 s. Il tempo dall'avvio del test è stato di 134,6 s e include l'attesa prima di inviare Invio al menu. La misura FPS principale nella tabella usa il contatore DXGI.

Nella finestra lunga la mediana del tempo di preparazione è risultata circa 20–21 ms per entrambi i percorsi. Il contatore della coda stimava la GPU impegnata per quasi tutta la finestra, con frame da circa 113 ms nel percorso TAA2U a 1080p. Questa stima riguarda la coda e non attribuisce il costo al singolo shader. I dati non indicano che abbassare il budget texture sia sufficiente per ottenere un frame da 33,33 ms.

## Combinazione più rapida misurata sul M1 Max

Ho mantenuto la stessa build Wave 12, TAA2U, FastWine, cache iniziali, texture al 70% e sincronia MSync attiva, passando da uscita 1080p a 720p. La scala interna resta al 50%. Le catture mostrano la stessa inquadratura del molo, con uno scarto stimato nullo dello sfondo a 320×180.

| Uscita TAA2U | FPS al molo | Present accettati nel tratto verificato | Mediana su ~80 s | FPS aggregati su ~80 s |
| --- | ---: | ---: | ---: | ---: |
| 1080p | 9,06 | 49/49 in 5,406 s | 8,80 | 8,86 |
| 720p | 10,49 | 44/44 in 4,196 s | 10,38 | 10,30 |

Al 720p sono state accettate 816 presentazioni in 79,19 s, con 5.852 draw mediani. Dal primo log al primo intervallo di free roam sono passati 79,5 s. I 30 FPS in Storia non sono stati raggiunti.

Nel worktree sperimentale, il comando corrispondente è `./Play.command --fast-start --m1-max --metalfx 0`. La verifica `--check` conferma FastWine, TAA2U a 720p, scala 50% e texture al 70%. Il controllo in Storia del launcher installato con FastWine è stato eseguito a 1080p e ha raggiunto il primo campione di free roam 59,0 s dopo Invio.

Sono passati 36 test rapidi del repository e 2 test Rust della coda di rilascio. La catena di sette patch applica dal commit fissato con `git apply --check --whitespace=error`. Il ramo locale `main` è a `23e4e643f`, Recovery è rimasto fuori dalle prove e il salvataggio originale coincide con la copia congelata. Le sessioni di benchmark sono state chiuse.

## Follow-up at the dock and startup retirement

GA1 and GB1 used the same instrumented executable, Series S, 720p at 50% scale, TAA2U, warm cache copies, FastWine 26.3, MSync enabled and the 70% texture budget. The runtime logs confirm 160×90 probes for GA1 and 80×45 for GB1. The checks found zero estimated background offset in the four dock captures at 320×180. Background-edge correlations against the first GA1 capture were 0.947–0.962 for the other three. This checks camera alignment and leaves lighting quality unverified.

| Probe grid | Dock DXGI FPS | Accepted presents | World DXGI FPS | World presents / duration |
| --- | ---: | ---: | ---: | ---: |
| 160×90 (GA1) | 11.49 | 48/48 in 4.177 s | 10.49 | 828 / 78.936 s |
| 80×45 (GB1) | 9.95 | 51/51 in 5.128 s | 10.63 | 846 / 79.623 s |

GB1 ran second. Its longer window gained 0.14 FPS, and its matched dock window lost 1.54 FPS. The draws per attempt also differed. The lab profile keeps the 160×90 grid. Both results count accepted DXGI presents. The 30 FPS gameplay target requires a frame budget of 33.3 ms, compared with about 95 ms per accepted present in GA1's world window.

The GP1 diagnosis used `list-sync:60`. The dominant buckets in the recorded reports were lists with no labelled operations and prelude copies. The profiler inserts a fence wait per list on sampled frames, and its empty bucket also includes barriers. Its timings cannot isolate an ambient dispatch or show that the unlabelled lists are safe to remove. A follow-up should count actual barrier and copy operations and compare asynchronous submission profiles before changing their ordering.

The synchronization review also found that the FIFO and ordered retirement paths treated submission zero as eligible before the full lag elapsed. Both queues now honor the startup lag, and memory telemetry uses the same eligibility rule. This is a startup lifetime fix. The A/B results above predate it.
