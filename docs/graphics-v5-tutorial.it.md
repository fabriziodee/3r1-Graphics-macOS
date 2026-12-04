# Installare e avviare Graphics V5 su macOS

[English tutorial](graphics-v5-tutorial.md) · [README italiano](../README.it.md) · [English README](../README.md)

## 1. Prepara il Mac

- Usa un Mac Apple Silicon con Rosetta, gli strumenti da riga di comando di Xcode, [Homebrew](https://brew.sh/) e [Rustup](https://rustup.rs/).
- Installa [CrossOver](https://www.codeweavers.com/crossover). Il riferimento del progetto è CrossOver 26.3 con D3DMetal. Crea una bottle Windows 10 a 64 bit chiamata `GraphicsV5`, seleziona **D3DMetal** nelle impostazioni grafiche e chiudi le app aperte nella bottle.
- Procurati una copia Xbox Series compatibile e autorizzata già disponibile come file leggibili sul Mac. Serve la cartella che contiene `game_scarlett_master.exe` insieme ai relativi dati. Il launcher usa quella cartella sul posto.
- Scarica il pacchetto Windows x64 dalle [release ufficiali di DirectX Shader Compiler](https://github.com/microsoft/DirectXShaderCompiler/releases), estrailo e individua `bin/x64`, che contiene `dxcompiler.dll` e `dxil.dll`.

Per installare il compilatore Windows richiesto dalla build, esegui questo comando in Terminale.

```bash
brew install mingw-w64
```

## 2. Compila il runtime e salva i percorsi

Scarica il repository e apri la sua cartella in Terminale.

```bash
git clone https://github.com/fabriziodee/3r1-Graphics-macOS.git
cd 3r1-Graphics-macOS
bash Setup.command
```

Quando richiesto, incolla i due percorsi assoluti, uno per riga e senza virgolette. Per passare i percorsi direttamente o usare un nome bottle diverso, usa:

```bash
bash Setup.command \
  --game-dir "/percorso/alla/cartella/del gioco" \
  --dxc-dir "/percorso/a/DXC/bin/x64" \
  --bottle GraphicsV5
```

Il setup scarica la revisione fissata di VIctory, applica le patch Graphics V5, compila la build release Windows x64 GNU con Rust 1.98.1 e installa il runtime e le DLL in `~/Library/Application Support/3r1/Graphics-V5/bin`. Registra gli hash locali per il controllo all'avvio. Se riesegui il setup con un'installazione integra, aggiorna il percorso del gioco o il nome della bottle senza ricompilare. La prima compilazione online richiede connessione e spazio disco per sorgenti e output Cargo.

## 3. Verifica e avvia

```bash
bash Play.command --check
bash Play.command
```

`--check` verifica i percorsi, la bottle e l'integrità dei file senza avviare il gioco. Dopo il setup puoi anche aprire `Play.command` dal Finder. Al primo avvio il runtime deve popolare la cache degli shader. Il caricamento iniziale può richiedere tempo e alcune parti della scena possono apparire incomplete mentre si compilano le pipeline.

| Configurazione | Profilo predefinito |
| --- | --- |
| Compatibilità | CrossOver, D3DMetal con Metal 4 e Rosetta AVX |
| Profilo console | Series S |
| Output / rendering | 1920×1080 / 50% |
| Memoria texture | 70% |
| Trasferimenti | ZeroCopy per alias, pool e tile, con raggruppamento delle copie |
| Rendering e audio | Upscaler temporale del gioco, coppie Wave32, recupero delle mesh e dell'acqua, audio downmix |

Per provare il profilo al 55% con la stessa build:

```bash
bash Play.command --texture-budget 55
```

Per il runtime facoltativo Rosetta/CPU/UMA e l'overlay GPTK, consulta la [guida ai profili sperimentali](graphics-v5-experimental.md). Conserva la baseline per i confronti.

## 4. FastWine 26.3 (facoltativo)

Inizia con CrossOver standard. Per usare il wineserver FastWine compilato per CrossOver 26.3 sullo stesso Mac, esci dagli altri programmi nella bottle. Salva il percorso nel setup per averlo anche quando avvii dal Finder.

```bash
bash Setup.command --game-dir "/percorso/alla/cartella/del gioco" \
  --bottle GraphicsV5 --fast-server "/percorso/a/FastWine/bin/wineserver"
bash Play.command --check
bash Play.command
```

L'esempio presuppone un runtime integro già installato; alla prima installazione aggiungi anche `--dxc-dir`.

### Compilare FastWine 26.3

La prova prestazionale di riferimento usava il wineserver con la patch RBTree. Per replicarlo, scarica ed estrai i [sorgenti ufficiali di CrossOver 26.3.0](https://www.codeweavers.com/crossover/source). Imposta il percorso alla cartella estratta che contiene `sources/wine`, poi usa un Terminale Apple Silicon.

```bash
cx_src="/percorso/alla/cartella/estratta"
fastwine_dir=$(mktemp -d "$HOME/3r1-FastWine-26.3.XXXXXXXX")
patch_url="https://raw.githubusercontent.com/Ahmet-Dedeler/VIctory/d28238f9da092b4d6a851de01ff5191cfaf295c1/mac/patches/wineserver-views-rbtree.patch"

curl -fL "$patch_url" -o "$fastwine_dir/wineserver-views-rbtree.patch"
(
  set -e
  cd "$cx_src/sources/wine"
  git apply --check "$fastwine_dir/wineserver-views-rbtree.patch"
  git apply "$fastwine_dir/wineserver-views-rbtree.patch"
  mkdir "$fastwine_dir/build" "$fastwine_dir/bin" "$fastwine_dir/share"
  cd "$fastwine_dir/build"
  "$cx_src/sources/wine/configure" \
    --build=x86_64-apple-darwin --host=x86_64-apple-darwin \
    --enable-archs=x86_64 --without-x --without-freetype --without-gnutls \
    --without-vulkan CC="/usr/bin/clang -arch x86_64" CXX="/usr/bin/clang++ -arch x86_64"
  make -j4 server/wineserver
  cp server/wineserver "$fastwine_dir/bin/"
  ln -s "/Applications/CrossOver.app/Contents/SharedSupport/CrossOver/share/wine" "$fastwine_dir/share/wine"
)
printf '%s\n' "$fastwine_dir/bin/wineserver"
```

Se CrossOver è installato altrove, adatta il percorso del collegamento `share/wine`. Passa il percorso stampato al setup con `--fast-server`. [Attribuzione della patch e riferimento upstream](https://github.com/Ahmet-Dedeler/VIctory/blob/d28238f9da092b4d6a851de01ff5191cfaf295c1/mac/README.md#two-wine-patches-optional-both-for-crossovers-263-source)

## Dove trovare configurazione, cache e log

- I dati locali del runtime, compresa la cache, si trovano in `~/Library/Application Support/3r1/Graphics-V5`. La cartella `logs` contiene un file separato per ogni sessione. Terminale stampa il percorso esatto all'avvio.
- Se CrossOver usa un'altra posizione, imposta `GRAPHICS_V5_CROSSOVER_APP` con il percorso assoluto a `CrossOver.app` e `GRAPHICS_V5_BOTTLES` con il percorso assoluto alla cartella che contiene le bottle. Usa gli stessi valori durante setup e avvio.
- Per isolare una nuova build o un nuovo profilo senza sovrascrivere l'installazione corrente, imposta `GRAPHICS_V5_HOME` a una cartella assoluta diversa prima di eseguire il setup e il launcher.
- Se rimane `session.lock` dopo un arresto forzato, verifica che la sessione sia terminata e rimuovi con `rmdir` soltanto quella cartella vuota. Un normale arresto del launcher la rimuove automaticamente.
- Per una segnalazione, indica chip, RAM, versione di macOS e CrossOver, backend, profilo texture, durata, scena e statistiche. Condividi solo misure ripulite dai dati personali. [Issue di prestazioni](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22)

[Checkpoint e limiti misurati](graphics-v5-checkpoint.md) · [Roadmap](../ROADMAP.md)


## Note sulla compatibilità

Il launcher è sperimentale, non un porting nativo né una garanzia di giocabilità. Usa solo installazioni autorizzate. Non condividere eseguibili, dati di gioco, chiavi o log non anonimizzati. Il profilo FastWine è facoltativo; per una prima prova usa CrossOver standard. Le istruzioni del launcher e alcuni messaggi di errore possono essere in italiano. La compilazione e l'avvio vanno verificati sul proprio Mac.

Per l'uso avanzato, `bash Setup.command --help` mostra anche `--source-repo` e `--offline` (richiede checkout locale e dipendenze Cargo e toolchain già disponibili). Se usi FastWine, applica la patch a una copia pulita separata dei sorgenti di CrossOver.

## Risoluzione dei problemi

| Problema | Controllo |
| --- | --- |
| Eseguibile non trovato | Seleziona la cartella che contiene l'eseguibile, non il singolo file. |
| CrossOver o bottle non trovati | Controlla la posizione dell'app e crea la bottle a 64 bit con il nome previsto. |
| DLL DXC mancanti o architettura errata | Usa il pacchetto Windows x64 ufficiale, non ARM64 o x86. |
| Compilazione fallita | Leggi il log della build; controlla Rustup, Homebrew, MinGW e spazio libero. |
| Verifica integrità fallita | Ripristina i file originali o usa un'installazione isolata. Non saltare il controllo hash. |
| Caricamento lento o rendering incompleto | Registra fase, stato cache e log; la compatibilità grafica è sperimentale. |
| Blocco sessione dopo arresto forzato | Verifica che non esistano sessioni attive e usa `rmdir` solo sulla cartella lock vuota. |
| `could not find …victory.exe in …drive_c` all'avvio, uscita 2 | In CrossOver 26.3 `--cx-app` cerca un percorso senza lettera di unità dentro `drive_c` della bottle. Usa un launcher che passa il runtime come `Z:/…/victory.exe`; il percorso del gioco usa già `Z:`. |

Nelle segnalazioni specifica anche revisione esatta, stato cache, FPS reali di presentazione, frame time e blocchi; separa menu e caricamento dal rendering del mondo. Condividi esclusivamente misure anonimizzate e fixture sintetiche originali.
