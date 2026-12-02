# Mesh indiretto — confronto A/B in Storia

Prove offline del 2 dicembre 2026 su MacBook Pro M1 Max con macOS 27.3, CrossOver 26.3 e D3DMetal 4.0 beta 3. Sorgente Wave 10 ancorato a VIctory `d28238f`. Uscita a 1920×1080 con scala interna del 50%, profilo Series S e cadenza richiesta dal gioco. Frame generation disattivata. Prove e analisi assistite da IA.

- **A** usa due operazioni atomiche per record mesh nella memoria condivisa del gruppo.
- **B** calcola massimo e totale delle richieste mesh nella riduzione già eseguita dal gruppo nel pass che limita gli argomenti indiretti. Gli argomenti del compute restano scalari in entrambe le build.

Ho compilato due eseguibili release dagli stessi sorgenti. Il test hardware D3D12 ha verificato l’uguaglianza di 96 record sintetici e cinque contatori. Ogni sessione in Storia è partita con nuove copie della stessa cache calda di shader e pipeline, dello stesso salvataggio post-prologo e delle impostazioni usate nel confronto compute. Ho premuto Invio solo per avviare Storia e ho verificato la lettura del salvataggio `SARC0015`.

La misura usa i `Present` del runtime restituiti con `S_OK` da DXGI, divisi per la durata degli intervalli inclusi. Ho tenuto gli intervalli completi con almeno 5.000 draw per presentazione tentata, escludendo 1,5 s dopo la prima cattura e 1,5 s prima della seconda. Le catture ai fotogrammi 32 e 112 della scena ad alto carico servono per verificare l’inquadratura di Jason al parapetto del molo. La scansione fisica del display è fuori dalla misura.

| Prova | Build | Present accettati | Durata | FPS aggregati | Mediana FPS per intervallo | Draw mediani per presentazione |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A1 | Atomiche | 52 | 8,811 s | 5,90 | 6,09 | 5.696,5 |
| B1 | Riduzione | 56 | 9,869 s | 5,67 | 6,20 | 6.068 |
| A2 | Atomiche | 53 | 9,257 s | 5,73 | 5,88 | 6.015 |
| B2 | Riduzione | 59 | 8,865 s | 6,66 | 6,82 | 5.846 |

L’ordine effettivo è stato A1, B1, A2, B2. Le otto catture sono state verificate visivamente. L’allineamento dei riferimenti fissi sullo sfondo ha dato zero pixel di spostamento relativo su immagini ridotte a 320×180. La posa di Jason, dovuta all’animazione di attesa, variava. DXGI ha accettato tutte le 220 presentazioni tentate nelle finestre misurate.

## Esito

- B ha registrato −3,9% nella prima coppia e +16,2% nella seconda. Il carico variava anche a inquadratura fissa. In B1 c’erano il 6,5% di draw mediani in più rispetto ad A1. In B2 ce n’erano il 2,8% in meno rispetto ad A2. Nelle due coppie, gli intervalli di A e B non avevano valori di draw per presentazione entro l’1% l’uno dall’altro.
- Come controllo esplorativo, le sessioni adiacenti B1 e A2 avevano carichi più vicini. Tenendo gli intervalli con almeno un corrispondente entro l’1% nell’altra sessione, si ottengono 5,61 FPS per A2 su sette intervalli e 5,67 FPS per B1 su nove. La differenza è di circa +1,2% con B. Il controllo si basa su campioni brevi e usa il numero di draw come indicatore parziale del carico.
- L’A/B non mostra un guadagno ripetibile. Il launcher conserva le atomiche per il mesh e le letture scalari per il compute. `main` resta a `23e4e643f`. Recovery e i salvataggi originali sono rimasti intatti.

## Impronte SHA-256 degli eseguibili

| Build | SHA-256 |
| --- | --- |
| A | `0ca576ad70fdf4de34741f084bcdf598d8d4dc10d02ca278659c48a4afd488ae` |
| B | `9b197608e48b57adb7c8fc2e1c8e39f0d89513689e370f6e2017159dc11a02ae` |
