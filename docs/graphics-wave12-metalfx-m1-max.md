# Graphics Wave 12 su M1 Max — MetalFX Temporal in Storia

Prova del 2 dicembre 2026 su MacBook Pro M1 Max da 32 GB, alimentato da rete, con macOS 27.3, CrossOver 26.3 e D3DMetal 4.0 beta 3. La punta di Graphics su GitHub era `9f4357a6eaae14681811e083baf58168c1c37dd0`, merge di Wave 12. Ho ricreato la catena di patch pubblicata sul runtime VIctory `d28238f9da092b4d6a851de01ff5191cfaf295c1`. Build Windows x64 GNU release con Rust 1.98.1 e dipendenze bloccate. Prova e analisi assistite da IA. [Wave 12](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/42)

Ho usato le impostazioni del profilo sperimentale di Graphics, Series S, uscita 1920×1080 e scala 0,35, con il bridge MetalFX Temporal di Wave 11 in una copia isolata di CrossOver. Cadenza richiesta dal gioco, frame generation disattivata e profilo GPU dettagliato disattivato. Ho aggiunto alla build solo il contatore DXGI, due catture di verifica e la conferma della lettura dello slot. La sessione usa copie della cache calda di shader e pipeline e del salvataggio post-prologo `SARC0015`. [Wave 11](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/41)

Gli FPS riportati sono le presentazioni con esito `S_OK` di DXGI divise per la durata degli intervalli inclusi. Ho tenuto gli intervalli completi con almeno 5.000 draw per presentazione tentata, fra due catture di controllo, escludendo 1,5 s vicino a ogni cattura. Menu e caricamenti sono esclusi. La scansione fisica del display è fuori dalla misura.

## Risultati

| Build e configurazione | Present accettati | Durata | FPS aggregati | Mediana FPS per intervallo | Draw mediani per presentazione |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wave 12 completa, MetalFX Temporal | 50 | 7,676 s | 6,51 | 6,93 | 6.001 |
| Stessa build con `VICTORY_JOIN_PARTS=4` | 54 | 8,444 s | 6,39 | 6,89 | 5.440,5 |

MetalFX Temporal ha inizializzato il contesto e completato il primo upscale da 672×378 a 1920×1080 in entrambe le sessioni. Le quattro catture mostrano Jason al parapetto del molo. I riferimenti statici hanno dato zero pixel di spostamento relativo su immagini ridotte a 320×180. Tutte le 104 presentazioni del campione sono state accettate da DXGI.

Nella variante con raggruppamento il log ha registrato circa dodici submission preparate insieme alla precedente per fotogramma, contro zero con il profilo pubblicato. Il tempo del thread di preparazione è sceso in molti intervalli, senza un aumento degli FPS. Le due finestre sono brevi e la seconda ha circa il 9% di draw mediani in meno, perciò la differenza di FPS non è una stima isolata del costo del raggruppamento.

La build completa con MetalFX ha impiegato circa 154 ms per presentazione nella finestra di Storia. Per sostenere 30 FPS il budget è di 33,33 ms. Il contatore di attività della coda stimava la GPU impegnata per il 60–79% del tempo negli ultimi intervalli del primo passaggio. Il log riporta anche draw saltati per pipeline assenti. Questi risultati valgono per la scena provata e lasciano aperta la correttezza grafica completa.

Il raggruppamento resta disattivato nel launcher. `main`, Recovery, l’installazione CrossOver originale e i salvataggi originali sono rimasti intatti.

SHA-256 dell’eseguibile misurato `8657188c7e995cc5d39167a08e53a8298c8f875a97944f84276036b4a73e1311`.
