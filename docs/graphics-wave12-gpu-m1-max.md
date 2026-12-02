# GPU Graphics Wave 12 sul molo — clamp e builder BVH

Prove offline del 2 dicembre 2026 su MacBook Pro M1 Max con macOS 27.3, CrossOver 26.3 e D3DMetal 4.0 beta 3. Sorgente VIctory `d28238f9da092b4d6a851de01ff5191cfaf295c1` con la catena Graphics al merge `9f4357a6eaae14681811e083baf58168c1c37dd0`. Series S, uscita 1920×1080 e MetalFX Temporal a scala 0,35, cadenza richiesta dal gioco e frame generation disattivata. Prove e analisi assistite da IA. [Wave 12](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/42)

## Passaggio GPU e correzione

Nella precedente profilazione Wave 10 per lista sul molo, la lista ricorrente più costosa fra quelle con lavoro di rendering è arrivata a 17,55–21,88 ms. Contiene dispatch indiretti del resolve dei riflessi e altri shader, con sei passaggi del clamp degli argomenti. Il profiler attribuisce il tempo alla lista intera. La misura del singolo shader resta aperta.

Il clamp pubblicato registra sempre 16 gruppi, anche quando il numero effettivo di record richiede una griglia più piccola. La variante sperimentale legge le dimensioni della griglia dalla testata della tabella upload già usata dal clamp e lancia solo i gruppi che contengono record. Algoritmo, budget, barriere, letture scalari e mesh della baseline sono conservati. La variante è opt-in con `VICTORY_CLAMP_TIGHT_GRID=1`. Il confronto sintetico su D3DMetal ha avuto esito positivo per 0, 1, 63, 64, 65 e 1.024 record misti e per i cinque contatori.

## Ray tracing sul M1 Max

Il builder BVH viene già saltato dal profilo e il traduttore usa l’esito di mancata intersezione quando il builder è disattivato. Alcuni passaggi chiamati “ray tracing” producono comunque dati di riflessione o illuminazione utilizzati dal renderer senza traversal. Ho lasciato attivi quei passaggi.

La nuova build scarta le pipeline identificate dal rilevatore esistente del builder prima di copiare gli shader nella cache, costruire una pipeline host o accodare il precaricamento. Gli oggetti che il titolo usa per identificare gli stage esistono ancora e i dispatch del builder restano bloccati. Se il builder è richiesto esplicitamente, il percorso precedente continua a essere utilizzato. Nel passaggio C1 sono state omesse 53 creazioni di pipeline, per 679.688 byte complessivi di shader in ingresso. Il conteggio dei byte può includere richieste duplicate e riguarda i dati in ingresso. La variazione della memoria residente e del tempo di precaricamento resta da misurare separatamente.

## Misure reali in Storia

Jason è stato caricato da `SARC0015`, con copie indipendenti delle stesse cache calde. La misura conta gli intervalli completi con almeno 5.000 draw per presentazione tentata e restituzione `S_OK` da DXGI. Le catture ai margini verificano la scena del parapetto. Le finestre più brevi riducono la probabilità della panoramica automatica osservata nella prima prova.

| Configurazione | Present accettati | Durata | FPS aggregati | Draw mediani per presentazione |
| --- | ---: | ---: | ---: | ---: |
| A1 · Wave 12, griglia fissa | 59 | 8,643 s | 6,83 | 5.745,5 |
| C1 · Griglia fissa, pipeline BVH omesse | 20 | 3,181 s | 6,29 | 5.737 |
| B2 · Griglia dinamica, gestione BVH di baseline | 23 | 4,395 s | 5,23 | 5.610,5 |

Nelle tre finestre valide i riferimenti fissi hanno dato zero pixel di spostamento relativo su immagini ridotte a 320×180. Ho escluso la prima prova della griglia dinamica per una panoramica automatica osservata fra le catture. A1 usa i checkpoint 32 e 112 con un margine di 1,5 s. C1 e B2 usano i checkpoint 24 e 60 con un margine di 1 s. Le finestre sono brevi e le fasce di draw di A1 e B2 non si sovrappongono. La griglia dinamica non ha mostrato un aumento degli FPS. Il tempo GPU del clamp isolato e l’effetto netto della rimozione BVH sul frame time non sono stati misurati. I 30 FPS in Storia restano aperti.

Entrambi gli eseguibili Windows x64 GNU release hanno compilato con Rust 1.98.1 e dipendenze bloccate. Le due patch applicano alla Wave 12 pubblicata, insieme o separatamente, con `git apply --check --whitespace=error`. Conservate nel ramo sperimentale come `docs/graphics-wave12-clamp-tight-grid.patch` e `docs/graphics-wave12-disabled-bvh-pipelines.patch`. Le variazioni di misurazione restano nel laboratorio. Launcher attivo, `main`, Recovery e salvataggi originali sono rimasti intatti.

## Verifica degli aggiornamenti Wave 12 di Yomariano

| Aggiornamento | Runtime completo provato | Profilo normale del worktree |
| --- | --- | --- |
| Clamp del bias MIP e maschera reattiva opt-in | Presente. Il log a scala 0,35 conferma il clamp a −2. La maschera resta spenta per impostazione predefinita. | Manca nel file patch selezionato da Setup. |
| Heap con gruppi adattivi, slot dinamici, descrittori condivisi e null, rilascio in batch, bypass delle copie in-place | Presenti nella catena completa. | Disponibili come port parziale separato per i descrittori e le copie. |
| Cattura filtrata 2×2, opzione full-res e controllo limiti in `pack_rgb_rows` | Presenti nei sorgenti del runtime provato. | Mancano nella patch che Setup seleziona per il profilo normale. |
| Tabelle Waves 7–12 in entrambi i README, guida sperimentale e aggiornamento dei test repository | Presenti su GitHub. I test runtime della PR sono presenti nella catena di sorgenti. | I quattro file locali differiscono dalle versioni pubblicate. |

La patch pubblicata e quella usata per ricostruire il runtime hanno lo stesso blob Git `46b2e8bbfffae88199761e6cb28a7df9634ac37c`. La patch usata dal normale `--macos-perf` locale ha blob `937856cbddfcfe9d4769fd0f000d89db19b5c904`. Fra Wave 11 e Wave 12 ho verificato l’identità di `victory-shader`, `shader_cache.rs` e `gameinput.rs`. Il confronto in Storia usa le cache calde. La matrice dei test della PR e i benchmark M5 Pro del collaboratore non sono stati ripetuti in questa prova sul M1 Max. [Verifica della PR #42](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/42)
