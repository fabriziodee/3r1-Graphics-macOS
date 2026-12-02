# Compute indiretto — confronto A–B–A–B sul molo

Verifica offline sul MacBook Pro M1 Max con macOS 27.3, CrossOver 26.3 e D3DMetal 4.0 beta 3. Sorgente Wave 10 ancorato a VIctory `d28238f`. Uscita a 1920×1080 con scala interna del 50%, cadenza richiesta dal gioco e profilo Series S. Prove e analisi assistite da IA.

Ho compilato due eseguibili release dagli stessi sorgenti. A usa le letture scalari; B usa una lettura a tre componenti per caricare gli argomenti del compute nel clamp in batch. La variante mesh è disattivata in entrambi. Ogni sessione ha usato una copia dello stesso salvataggio post-prologo e dello stesso insieme di pipeline e shader in cache, in una bottle isolata.

La verifica dell'inquadratura usa due fotogrammi generati dal renderer, uno prima e uno dopo la finestra utile di ogni prova. Controllo di Jason al parapetto e allineamento degli edifici e del molo. I fotogrammi di verifica sono conservati localmente e restano fuori dal rapporto.

Gli FPS sono i `Present` del runtime restituiti con `S_OK` da DXGI, divisi per la durata degli intervalli inclusi. Ho tenuto gli intervalli completi con almeno 5.000 draw per presentazione tentata, escludendo 1,5 s dopo la prima cattura e 1,5 s prima della seconda. Frame generation disattivata. Questa misura riguarda le presentazioni del runtime. La scansione fisica del display è fuori dalla misura.

| Ordine | Build | Present accettati | Durata | FPS aggregati | Mediana FPS per intervallo | Draw mediani per presentazione |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A1 | Scalare | 183 | 28,261 s | 6,48 | 6,74 | 5.871 |
| B1 | `Load3` | 179 | 32,073 s | 5,58 | 5,90 | 5.982 |
| A3 | Scalare | 61 | 9,635 s | 6,33 | 6,33 | 5.965 |
| B3 | `Load3` | 52 | 8,966 s | 5,80 | 6,06 | 6.103,5 |

L’ordine effettivo è stato A1, B1, A2, B2, A3, B3. Durante A2 la camera è passata a un campo più largo, quindi ho escluso l’intera coppia A2/B2. Ho ripetuto entrambe le build con una finestra di cattura più breve, dai fotogrammi 32 a 112 della scena ad alto numero di draw. La prima coppia usava i fotogrammi 32 e 232. Negli otto fotogrammi di controllo validi i riferimenti statici hanno dato uno spostamento relativo di zero pixel su immagini ridotte a 320×180. Il gioco ha letto lo slot post-prologo `SARC0015` in ogni prova. I salvataggi originali coincidono ancora con la copia congelata prima delle prove.

Nelle finestre confrontabili B ha prodotto il 13,8% di FPS in meno nella prima coppia e l’8,4% in meno nella seconda. DXGI ha accettato tutte le 475 presentazioni tentate in quelle finestre. B ha avuto circa il 2% di draw mediani in più in entrambe le coppie. Il confronto non dimostra un guadagno con `Load3` e la differenza di carico limita la stima del suo costo. La variante resta fuori dal launcher. Mesh, main e Recovery sono rimasti intatti.

## Impronte SHA-256 degli eseguibili

| Prova | Build A | Build B |
| --- | --- | --- |
| A1/B1 | `d6c009b9d8bd787ed021f02fa33203b16fba8a99bcdfb3f4862c27ef085955ba` | `4d89c9dbca5cdb00059a2da27d2a2c966c032a174078d4072ff939de24c28d2e` |
| A3/B3 | `19acfa6505eb802dfd4a368ae78efdd23f27ba39ede65eb691b855f405004d81` | `6527006365e918d1614ffc76a69627896a5114b0408a05ad6a413f6ea88152d8` |
