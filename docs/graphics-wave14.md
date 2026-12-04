# Graphics Wave 14.1

Il profilo sperimentale `--wave14` applica la catena Wave 13 allo snapshot VIctory
`d28238f9da092b4d6a851de01ff5191cfaf295c1`. Aggiunge lo scheduler 14.1, le guardie
budget 13.9.2, il budget adattivo, l'attesa rapida delle fence, le notifiche alle
texture alias e il riepilogo del prewarm. Compila in una cartella separata con
binari, cache, dati e log dedicati. Usa una bottle dedicata per isolare anche Wine.

```bash
bash Setup.command --wave14 --require-gptk4
bash Play.command --wave14 --check
```

Per una sessione di raccolta usa `bash Play.command --wave14 --pipeline-book`.
Al termine, usa `bash Play.command --wave14 --warm-used` per preparare con tre
processi le pipeline presenti anche nella lista d'uso della stessa cache.
L'avvio normale lascia spento il catalogo. Il riepilogo mostra separatamente le
risposte dei processi, le pipeline host prodotte, i casi senza pipeline e le
interruzioni dei processi.

## Opzioni sperimentali

Imposta a `1` una variabile prima di `bash Play.command --wave14` per attivarla.

| Variabile | Effetto |
| --- | --- |
| `VICTORY_3R1_TEXTURE_SKIP_EXHAUSTED` | Salta la selezione ordinaria delle texture quando il budget del frame è esaurito. |
| `VICTORY_3R1_ADAPTIVE_TEXTURE` | Abilita il budget texture adattivo. |
| `VICTORY_3R1_FAST_FENCE` | Usa intervalli di polling di 8 ms per le attese macOS. Una fence che segnala la rimozione del dispositivo termina il runtime. |
| `VICTORY_3R1_ALIAS_TEXTURES` | Inoltra le notifiche delle scritture shader alle viste note della stessa pagina. |

I test locali precedenti sulla build diagnostica 13.9.5 hanno riscontrato meno
draw saltate dopo il prewarm e un recupero più rapido nel test sintetico per
l'evento fence mancante. La raccolta del catalogo e la prova alias hanno ciascuna
registrato un crash, da investigare. Il gameplay, la resa delle texture e la
stabilità della catena Wave 14.1 richiedono una verifica con D3DMetal su GPU
fisica. Le prove sintetiche Metal UINT64 della Wave 13 restano in
`tools/metal_uint64_compat.swift`.

## Evidenze locali — 4 dicembre 2026

Runtime di riferimento: VIctory d28238f9da092b4d6a851de01ff5191cfaf295c1, catena di 11 patch, Rust 1.98.1. SHA-256 victory.exe: 26fdd944512b7172b6181a52b92c594baf1df18be6fbc591f87a99fedd7fae01. Il binario HD coincide con quello di riferimento; i controlli di integrità dei tre binari sono passati. Non è una prova di riproducibilità indipendente.

M1 Max 32 GB, CrossOver 26.3, D3DMetal 4.0b3 e FastWine. Due sessioni manuali sequenziali, circa 240 s ciascuna, output 1080p, scala 50%, TAA2U, budget texture 70%, opzioni sperimentali disattivate. I carichi non sono identici.

| Metrica host | 13.9.5 | 14.1 |
| --- | ---: | ---: |
| FPS mediani | 7.30 | 7.60 |
| ms/frame mediani | 137.1 | 131.1 |
| Draw saltate/frame mediane | 138 | 131 |
| Draw saltate ogni 1000 | 21.8 | 18.9 |
| Finestre 3D con almeno 1000 draw/frame | 45 | 46 |

Prove sintetiche su GPU fisica: clear/readback D3D12 (16 pixel RGBA) PASS, trasferimento buffer-texture PASS, guest entry sintetico exit 42 PASS. Recupero fence con evento mancante: 1001.607 ms con fast fence off, 9.344 ms con fast fence on; entrambe le prove PASS. Non equivale a un aumento degli FPS.

Dopo il consolidamento locale, il profilo HD a scala 67% ha mostrato una scena esterna visibile, con 7–8 FPS host e uptime fino a 5:55 nelle schermate dell'operatore. Restano ombre squadrate e artefatti multicolore. Le schermate non vengono distribuite. Nessuna prova dei 30 FPS reali sostenuti; nessuna equivalenza fra CI, test sintetici e gameplay.

Il profilo locale riutilizza una bottle esistente; chiudere ogni sessione prima di avviarne un'altra. Cache e dati dei profili restano separati. La Wave 13 rimane fallback.
