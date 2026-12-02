# Compute e mesh indiretti — prove D3DMetal 4

Prove offline del 2 dicembre 2026 su MacBook Pro M1 Max e macOS 27.3. Backend CrossOver 26.3 e D3DMetal 4.0 beta 3. Sorgente Wave 10 ancorato a VIctory `d28238f`, con rilascio ordinato e telemetria di memoria. Le sessioni usano lo stesso eseguibile Windows x64, SHA-256 `d756d93b442dd687bf38403edb1300c2eef3416820758ea945e0e351b797b3f8`.

Ogni avvio ha usato una copia indipendente delle stesse pipeline e degli stessi shader già in cache, del salvataggio indicato dall'utente e delle impostazioni. Il runtime ha verificato la lettura del salvataggio copiato. Il personaggio a schermo non è stato verificato dall'automazione. Uscita a 1920×1080, scala interna al 50%, Series S e cadenza richiesta dal gioco. Frame generation e `SERIAL_COMPUTE=0` erano disattivati.

**Compute indiretto** · `compute-load3` legge insieme i tre argomenti del dispatch nel clamp in batch. I limiti dei record, il budget e l'ordine dei dispatch restano quelli della baseline.

**Mesh indiretto** · `mesh-local-stats` combina massimo e totale delle richieste mesh nella riduzione che il gruppo esegue già. La baseline usa due atomiche in memoria condivisa per record. Le scritture dei contatori globali restano le stesse.

**Test su hardware** · Entrambi i cambiamenti hanno restituito gli stessi 96 record sintetici e gli stessi cinque contatori della baseline su D3DMetal 4. Il test usa più sorgenti e più gruppi del clamp.

## Misure

FPS aggregati calcolati dividendo i `Present` accettati da DXGI per la durata degli intervalli misurati. Il filtro richiede almeno 5.000 draw per presentazione tentata. Esclude quindi i menu e la maggior parte degli intervalli di caricamento. Sono presentazioni del runtime, senza stima delle scansioni fisiche del display. Le mediane sono per intervallo, non per singolo frame.

| Sessione | Present accettati | Durata | FPS aggregati | FPS mediani | Draw mediani per presentazione tentata |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 207 | 46,1 s | 4,49 | 4,64 | 5.819 |
| Compute indiretto | 217 | 44,1 s | 4,92 | 5,65 | 5.911 |
| Mesh indiretto | 256 | 45,9 s | 5,58 | 5,64 | 5.423 |
| Baseline, ripetizione | 267 | 45,6 s | 5,85 | 6,40 | 5.423 |

Tutti i 947 tentativi nelle finestre misurate sono stati accettati. Il test hardware e le prove sono stati eseguiti con assistenza IA.

## Esito

- **Compute.** Il primo confronto mostra +9,6% di FPS aggregati. Nella fascia sovrapposta tra 5.837 e 5.920 draw si passa da 5,02 FPS (9 intervalli) a 5,34 (20 intervalli). La variazione tra baseline e la diversa distribuzione del lavoro limitano questa evidenza. Il profiler ha attribuito circa 3,90 ms per frame al clamp nella prima baseline e 3,74 ms nella variante. Il miglioramento resta da riprodurre in una nuova coppia con la stessa inquadratura.
- **Mesh.** La seconda baseline offre un confronto molto più vicino. Tra 5.300 e 5.520 draw, la variante ha registrato 5,71 FPS (40 intervalli) e la baseline 5,86 (41 intervalli). Il tempo attribuito dal profiler al mesh indiretto è rimasto vicino a 30,5 ms in entrambe.
- **Decisione.** Integrazione nel launcher invariata. Le due varianti e il test sono conservati come patch di laboratorio con selezione esplicita tramite `VICTORY_INDIRECT_EXPERIMENT`. Nessun risultato dimostra 30 FPS in Storia.

`main` resta a `23e4e643f`. Recovery e i salvataggi originali sono rimasti intatti. La patch di ricerca è `docs/graphics-johnny-wave10-indirect-experiments.patch` e si applica ai sorgenti Wave 10 già preparati.
