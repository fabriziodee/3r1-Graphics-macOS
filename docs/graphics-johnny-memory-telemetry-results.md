# Telemetria di memoria D3DMetal

Verifica del 2 dicembre 2026 su Apple M1 Max e macOS 27.3. Laboratorio `research/johnny-graphics-memory`, VIctory `d28238f`, Rust 1.98.1 e target `x86_64-pc-windows-gnu`. Implementazione e test assistiti da IA.

## Raccolta

`Play.command --macos-perf --memory-telemetry` scrive nel log una riga `graphics memory sample` alla prima submission del runtime e poi a intervalli di almeno cinque secondi mentre arrivano nuove submission. Il log è indicato all'avvio. L'opzione richiede una build con la patch di telemetria presente nel manifesto. La raccolta è disattivata per impostazione predefinita.

| Campo | Significato |
| --- | --- |
| `elapsed_ms`, `frame`, `submitted_started`, `submitted_finished` | Riferimenti temporali e numeri di submission del runtime. |
| `retire_pending` | Riferimenti in attesa di rilascio, compresi quelli non ancora rilasciabili. Più riferimenti possono riguardare lo stesso oggetto. |
| `retire_eligible` | Riferimenti ancora accodati che hanno già raggiunto la soglia di rilascio. Una submission può completarsi durante il campionamento, quindi un valore isolato è indicativo. |
| `retire_oldest_target`, `retire_oldest_age_submissions` | Il target più vecchio in coda e il numero di submission completate oltre quel target. L'età è espressa in submission. |
| `process_private_bytes` | Memoria privata impegnata secondo l'API Windows. Con CrossOver 26.3 qui risulta indisponibile (`None`). |
| `process_working_set_bytes` | Working set del processo Windows, in byte, come riportato da Wine. |
| `dxgi_local_*`, `dxgi_nonlocal_*` | Uso e budget per segmento come riportati dal driver. Il valore `None` indica una misura indisponibile. |

## Confronto FIFO e coda ordinata

1. Da Johnny Lab, prepara una build con `Setup.command --macos-perf --retirement-baseline` e una con `Setup.command --macos-perf`, indicando due valori distinti e dedicati di `GRAPHICS_V5_HOME`. Usa gli stessi parametri di configurazione. Il manifesto della FIFO contiene solo la patch di telemetria tra le due patch Johnny. Quello della coda ordinata contiene entrambe.
2. Avvia le due build con `Play.command --macos-perf --memory-telemetry`, impostando ogni volta il rispettivo `GRAPHICS_V5_HOME`. Ripeti la stessa scena con parità di impostazioni e di riscaldamento delle cache.
3. Confronta `retire_eligible`, `retire_pending` e l'età più vecchia, poi l'andamento di `process_working_set_bytes` e dell'uso DXGI sulla stessa finestra temporale. Usa il confronto tra più sessioni per distinguere una tendenza da una singola oscillazione.

## Verifiche

- **PASS** · Applicazione delle patch sia sulla serie del laboratorio sia sulla serie Wave 10 ricostruita.
- **PASS** · Otto test del launcher. Coprono l'attivazione esplicita, il rifiuto di un runtime precedente, l'ordine delle patch e la distinzione tra build FIFO e ordinata.
- **PASS** · Cinque test Rust nativi della telemetria e del rilascio, con soglia di rilascio, coda fuori ordine, assenza di oggetti e cadenza dei campioni.
- **PASS** · Controllo Cargo release offline per la FIFO con telemetria. Build release Windows x64 per la coda ordinata con telemetria.
- **PASS** · Confronto sintetico con target accodati 80, 20, 20 e submission 84 completata. La FIFO riporta 3 riferimenti in attesa, di cui 2 già rilasciabili. La coda ordinata, dopo il rilascio, ne riporta 1 in attesa e 0 rilasciabili.
- **PASS** · Prova sintetica Wave 10 con una submission reale sotto CrossOver 26.3 e D3DMetal 3.0. Con telemetria attiva il log contiene un campione con un riferimento in attesa, working set di 114.278.400 byte e misure dei due segmenti DXGI. Con telemetria disattivata il log non contiene campioni. In entrambe le prove la submission è riuscita. Il test aveva un formatter aggiunto solo nella copia temporanea.
- Il contatore Windows della memoria privata restituisce zero su questa versione di CrossOver ed è registrato come `None`. Le altre misure restano disponibili separatamente.

Verifica sintetica senza avvio del gioco. Restano da misurare la crescita della memoria e l'effetto sul frame rate in una sessione A/B. `main` resta a `23e4e643f` e Recovery è rimasto fuori dalle prove.
