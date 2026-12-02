# Graphics D3DMetal — verifica verso 30 FPS

Prove offline del 2 dicembre 2026 su MacBook Pro M1 Max con macOS 27.3. La build Wave 10 deriva da VIctory `d28238f` e include il rilascio ordinato e la telemetria di memoria del ramo `research/johnny-graphics-memory`. CrossOver 26.3 e D3DMetal 4.0 beta 3 sono stati usati in una bottle di prova separata. Il gioco ha usato il proprio upscaler, senza frame generation.

La prova ha usato copie della cache Wave 10 con circa 240 MiB di pipeline e 337 MiB di shader, più il salvataggio fornito per il punto dopo il prologo. Il runtime ha aperto la libreria di pipeline e ha segnalato migliaia di hit della cache shader. La copia del profilo giocatore è stata aggiornata durante una prova. La finestra Wine non è risultata controllabile attraverso l'accessibilità e macOS ha rifiutato l'invio del tasto Invio tramite AppleScript. Il personaggio e la scena non sono stati verificati visivamente.

## Rendering 3D

Gli FPS sono i campioni periodici del runtime. La soglia di almeno 1.000 draw per frame esclude gran parte dell'avvio e dei menu. Il sottoinsieme oltre 5.000 draw per frame isola la fase con carico 3D più alto e stabile. I campioni non sono percentili per singolo frame.

| Prova | FPS mediani | Picco | Intervalli con almeno 1.000 draw/frame |
| --- | ---: | ---: | ---: |
| D3DMetal 3.0, cache fredda, ritmo illimitato | 0,2 | 0,3 | 9 |
| D3DMetal 4, cache copiata, ritmo illimitato | 3,0 | 6,7 | 5 |
| D3DMetal 4, ripetizione, ritmo illimitato | 4,6 | 8,4 | 7 |
| D3DMetal 4, scala 50%, cadenza del gioco | 7,15 | 7,9 | 36 |
| D3DMetal 4, scala 35%, cadenza del gioco | 5,8 | 7,1 | 14 |

Con almeno 5.000 draw per frame, il 50% ha dato **7,3 FPS mediani** in 31 intervalli e il 35% **6,65 FPS mediani** in 10 intervalli. Le prove sono osservazionali. La finestra al 35% è più breve e il percorso non è stato controllato visivamente. Il 35% resta una prova del laboratorio.

Al 50%, il profiler basato sulle fence ha stimato mediane di **121,93 ms di lavoro GPU e 22,96 ms di intervalli senza lavoro** nei 18 periodi con oltre 100 liste per frame. Il costo attribuito dal profiler è concentrato nelle submission con compute indiretto, mesh indiretto e compute. Lo stesso profilo ha stimato 112,03 ms di lavoro GPU al 35% in sette periodi. Entrambe le stime superano il budget totale di 33,33 ms per 30 FPS. Le categorie sono attribuzioni per submission e servono a scegliere il prossimo tratto da isolare.

Il primo avvio D3DMetal 4 ha avuto un'eccezione di accesso del titolo e successivi avvisi di attesa GPU. Le ripetizioni successive non hanno registrato un'eccezione non gestita nelle finestre osservate. Nessuna prova ha confermato 30 FPS durante il carico 3D.

## Video iniziale

La prova illimitata forzava `VICTORY_FPS_LIMIT=0`, sostituendo l'intervallo di 33,333 ms richiesto dal titolo con un intervallo di zero. Nella stessa fase a 14 draw per frame, due campioni riportavano 272,8 e 266,8 presentazioni al secondo.

Ho ripristinato il ritmo richiesto dal gioco nelle prove successive. Al 50%, dieci intervalli consecutivi nella fase a 14 draw per frame hanno riportato **30,0 FPS e 33,3 ms** su 45,9 secondi tra il primo e l'ultimo campione. Al 35% sono stati 19 intervalli consecutivi con la stessa cadenza. Resta un rallentamento nella prima finestra di caricamento. La prova verifica il ritmo registrato dal runtime. La fluidità visiva e la corrispondenza tra ogni presentazione e un fotogramma video distinto restano da verificare.

Il launcher del laboratorio usa già l'intervallo del titolo. Il test di regressione inietta `VICTORY_FPS_LIMIT=0` nell'ambiente esterno e controlla che entrambi i profili lo scartino. Tutti gli otto test del launcher sono passati, con assistenza IA. `main` resta a `23e4e643f`. Recovery e i salvataggi originali sono rimasti intatti.
