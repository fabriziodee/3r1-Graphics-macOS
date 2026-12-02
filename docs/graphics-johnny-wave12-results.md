# Graphics Wave 12 — descrittori e copie in Storia

Prove offline del 2 dicembre 2026 su MacBook Pro M1 Max con macOS 27.3, CrossOver 26.3 e D3DMetal 4.0 beta 3. Sorgente VIctory ancorato a `d28238f9da092b4d6a851de01ff5191cfaf295c1`. Implementazione e prove assistite da IA.

Ho verificato la cronologia della repository locale e le PR del collaboratore su GitHub. La build A usa la Wave 10 già provata sul Mac. La build B prende da Wave 12 la sincronizzazione parallela adattiva degli heap, le allocazioni in blocco degli slot dinamici, il riuso dei descrittori equivalenti e il taglio delle copie per risorse già residenti nella memoria visibile alla GPU. Il rilascio in batch passa dalla coda già ordinata per submission del laboratorio. [Wave 10](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/39) · [Wave 12](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/42)

Nello ZIP di Johnny ho verificato le parti su pipeline, heap e rilascio delle risorse, oltre al rapporto dei benchmark. La versione per Metal nativo usa API e strutture proprie. L’integrazione mantiene il rilascio differito già adattato al D3DMetal e usa l’implementazione D3DMetal di Wave 12 per i descrittori. I risultati pubblici Wave 11–12 su M5 Pro e i benchmark dello ZIP costituiscono misure su altri ambienti. La prova locale usa l’upscaler del gioco. [Wave 11](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/41)

## Test e misura in Storia

Jason è stato caricato dal salvataggio post-prologo `SARC0015`, con copie indipendenti delle stesse cache calde. Profilo Series S, uscita 1920×1080, scala 50% e cadenza richiesta dal gioco. Compute scalare e mesh di baseline in entrambe le sessioni. Frame generation disattivata.

Il confronto conta i `Present` del runtime restituiti con `S_OK` da DXGI, divisi per la durata degli intervalli completi con almeno 5.000 draw per presentazione tentata. Ho escluso 1,5 s dopo la prima cattura e prima della seconda. Le catture servono a verificare personaggio e inquadratura e rimangono nel laboratorio.

| Build | Present accettati | Durata | FPS aggregati | Mediana FPS per intervallo | Draw mediani per presentazione |
| --- | ---: | ---: | ---: | ---: | ---: |
| B · Wave 12, descrittori e copie | 56 | 9,487 s | 5,90 | 6,23 | 6.043 |
| A · Wave 10 | 54 | 8,836 s | 6,11 | 6,25 | 5.783 |

Ordine effettivo B, A. I quattro fotogrammi di controllo mostrano Jason al parapetto del molo, con zero pixel di spostamento dei riferimenti fissi su immagini ridotte a 320×180. DXGI ha accettato tutte le 110 presentazioni tentate. B ha registrato il 3,4% di FPS in meno con il 4,5% di draw mediani in più. Il campione è breve e le fasce di draw non si sovrappongono, perciò la differenza di FPS non isola il costo della patch. La build B ha completato la finestra senza gli avvisi `placed unordered texture view not mirrored`, comparsi dieci volte durante la sessione A.

Una sessione diagnostica separata con profilazione per lista ha mostrato liste da 17,55 a 21,88 ms che comprendevano il resolve del ray tracing, altri dispatch e il clamp indiretto. Sono tempi della lista intera, con il profiler attivo. Ho escluso questa sessione dall’A/B perché aggiunge lavoro di strumentazione e l’inquadratura si allarga prima della cattura finale.

## Esito e riproducibilità

Build Windows x64 GNU release riuscita con Rust 1.98.1 e dipendenze bloccate. Due test unitari della coda di rilascio sono passati, incluso il rilascio in batch per soglia di submission. La patch ha superato `git apply --check --whitespace=error` sulla base Wave 10 ricreata dal merge della PR #39, con le patch esistenti di telemetria e rilascio. La patch non modifica i sorgenti del traduttore shader, la cache shader o i percorsi compute e mesh indiretti.

La patch sperimentale è in `docs/graphics-johnny-wave12-descriptors.patch`. Serve la base Wave 10 pubblicata nella PR #39. Il file `graphics-v5-macos-perf.patch` già presente nel worktree è una revisione precedente. Il risultato locale resta lontano dai 30 FPS in Storia e il launcher mantiene la configurazione precedente. `main` resta a `23e4e643f`. Recovery e i salvataggi originali sono rimasti intatti.

| Build misurata | SHA-256 |
| --- | --- |
| A | `0ca576ad70fdf4de34741f084bcdf598d8d4dc10d02ca278659c48a4afd488ae` |
| B | `4b878671f1bfc943197e817a085a495bdab8d72e0cbb5e310153829cb36ba09d` |
