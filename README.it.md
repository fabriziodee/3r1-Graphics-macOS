# 3r1 Graphics macOS

**Ricerca sperimentale di compatibilità e prestazioni su Apple Silicon — Graphics V5, VIctory-first, D3DMetal-first.**

[English](README.md) · [Tutorial italiano](docs/graphics-v5-tutorial.it.md) · [English tutorial](docs/graphics-v5-tutorial.md) · [Roadmap](ROADMAP.md) · [Progressi](PROGRESS.md) · [CI](https://github.com/fabriziodee/3r1-Graphics-macOS/actions)

## Panoramica

3r1 Graphics macOS (già Leonida-macOS) è un progetto indipendente di ricerca sulla compatibilità e sulle prestazioni di una copia Xbox Series autorizzata e compatibile di GTA VI, tramite VIctory, CrossOver e D3DMetal. Non è un porting nativo né una versione ufficiale del gioco. Non distribuisce dati di gioco, eseguibili proprietari o chiavi.

## Checkpoint gameplay — 29 novembre 2026

La prova locale su MacBook Pro M1 Max, 32 GB, è arrivata alla scena della barca; l'operatore ha riportato acqua e riflessi nuovamente visibili.

![Graphics V5: scena della barca, onde e riflessi](docs/screenshots/graphics-v5-boat.jpg)

| Misura | Risultato locale |
| --- | --- |
| Tratto più lungo di telemetria del mondo | 29 min 44 s |
| FPS mediani nel tratto | 7,2 |
| Finestra di cinque minuti | 8,0 FPS mediani |
| Miglior campione | 9,8 FPS |
| Budget texture alternativo 55% | 6,7 FPS mediani in 6 min 28 s |

I campioni escludono menu e caricamento mediante una soglia di draw call; non provano input continuo o stabilità per tutta la sessione. È stato osservato anche un calo temporaneo a 1,7 FPS. Riproduzione indipendente, correttezza grafica completa e stabilità prolungata restano da verificare. [Misure e patch](docs/graphics-v5-checkpoint.md).

## Manutenzione del launcher — 1 dicembre 2026

Il branch `main` include la [PR #29](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/29), che corregge il percorso del runtime passato a `--cx-app` di CrossOver usando l'unità Wine `Z:`. Include anche un test di regressione con Wine simulato, senza file di gioco. È una correzione di compatibilità del launcher, non un nuovo benchmark di gameplay.

Per aggiornare un checkout esistente e privo di modifiche locali, usa `git pull --ff-only`. Integrate: [compatibilità D3DMetal 3 (#30)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/30), [manifest build (#32)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/32), [overlay GPTK (#33)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/33), [patch facoltative Rosetta/CPU/UMA (#34)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/34), [checkpoint del runtime (#26)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/26) e [storage ibrido facoltativo (#24)](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/24). Le correzioni post-merge unificano la selezione del backend e isolano la build sperimentale. Non sono ancora disponibili nuovi benchmark di gameplay. [Guida ai profili sperimentali](docs/graphics-v5-experimental.md).

La [PR #36 — Waves 7–8](https://github.com/fabriziodee/3r1-Graphics-macOS/pull/36) è integrata come profilo sperimentale facoltativo. Il contributore riporta 30,25 FPS mediani e 31,8 FPS sostenuti in una scena selezionata su Apple Silicon con 64 GB; la riproduzione su M1 Max e la CI post-merge restano da verificare.

## Requisiti e avvio rapido

- Mac Apple Silicon, Rosetta, Xcode Command Line Tools, Homebrew, Rustup e MinGW-w64.
- CrossOver 26.3 come riferimento, con bottle Windows 10 a 64 bit e D3DMetal.
- Installazione locale autorizzata e compatibile del gioco, DLL DXC Windows x64 dalle release ufficiali.

Segui il [tutorial italiano completo](docs/graphics-v5-tutorial.it.md) prima di eseguire i comandi:

```bash
git clone https://github.com/fabriziodee/3r1-Graphics-macOS.git
cd 3r1-Graphics-macOS
bash Setup.command
bash Play.command --check
bash Play.command
```

Il setup compila il runtime e salva i percorsi. Per le sessioni successive usa Play.command. I file di gioco rimangono nella posizione originale; cache e log rimangono locali. FastWine è facoltativo.

## Architettura e profilo Graphics V5

| Componente | Configurazione |
| --- | --- |
| Runtime | VIctory, revisione upstream fissata, due patch Graphics V5 |
| Backend | CrossOver / D3DMetal / Rosetta AVX |
| Profilo console | Series S |
| Output / scala | 1920×1080 / 50% |
| Texture | 70% predefinito; 55% per confronto |
| Ottimizzazioni | ZeroCopy, raggruppamento copie, recupero mesh shader e texture acqua XOR |
| FastWine | Opzionale, patch RBTree per CrossOver 26.3 |

Il profilo usa l'upscaler VIctory; MetalFX interno è disattivato. Il setup registra gli hash locali, che il launcher verifica all'avvio. [Patch e verifica tecnica](docs/graphics-v5-checkpoint.md).

## Roadmap

- Rendere ripetibile l'ingresso in storia, con rendering corretto e comandi reattivi.
- Raggiungere 60 minuti consecutivi di storia ad almeno 8 FPS mediani reali, senza crash o perdita di controllo.
- Confrontare budget texture, memoria, swap, frame time e FastWine.
- Validare separatamente 10, 15, 20 e 30 FPS; 60 FPS resta un obiettivo aspirazionale.
- Riprodurre su un secondo Mac Apple Silicon e verificare audio, salvataggi e transizioni.

[Roadmap completa](ROADMAP.md) · [Progressi e prove storiche](PROGRESS.md)

## Ricerca correlata: Native Metal

[3r1 Native Metal](https://github.com/fabriziodee/3r1-Native-Metal) è un progetto distinto di ricerca Metal ARM64. Graphics V5 rimane il percorso di riferimento VIctory / CrossOver / D3DMetal. I checkpoint e le prestazioni di Native Metal non sono funzionalità rilasciate in Graphics V5.

## Documentazione e storico

| Risorsa | Collegamento |
| --- | --- |
| Installazione e troubleshooting | [Italiano](docs/graphics-v5-tutorial.it.md) / [English](docs/graphics-v5-tutorial.md) |
| Checkpoint Graphics V5 | [Misure, patch e limiti](docs/graphics-v5-checkpoint.md) |
| Manifest e riproducibilità del runtime | [Controllo facoltativo, in inglese](docs/graphics-v5-reproducible-build.md) |
| Storico Leonida | [README originale archiviato](README.leonida-archive.md) |
| Smoke test e contributi | [Test VIctory](docs/victory-macos.md) / [Contribuire](CONTRIBUTING.md) |
| Upstream e crediti | [README upstream](README.upstream.md) |
| Issue e CI | [Issues](https://github.com/fabriziodee/3r1-Graphics-macOS/issues) / [Actions](https://github.com/fabriziodee/3r1-Graphics-macOS/actions) |

I risultati sintetici storici M1/M4, le prove GPU e i precedenti checkpoint sono conservati nell'archivio e in PROGRESS.md. Non equivalgono a una prova di gameplay completo; le vecchie dichiarazioni sullo stato non sostituiscono il checkpoint V5.

## Contribuire

Cerchiamo tester Apple Silicon: indica chip, RAM, versione macOS/CrossOver, backend, revisione, profilo, cache, durata, scena, FPS reali e frame time. Riporta menu e gameplay separatamente. Condividi solo log anonimizzati e fixture sintetiche originali. [Issue prestazioni #22](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22).

## Crediti e licenza

Grazie ai contributori di Leonida e VIctory, inclusa la [revisione VIctory fissata](https://github.com/Ahmet-Dedeler/VIctory/commit/d28238f9da092b4d6a851de01ff5191cfaf295c1), e ai progetti Wine, CrossOver e DirectX Shader Compiler. I componenti di terze parti conservano le rispettive licenze. Questo progetto non è affiliato a Rockstar Games o CodeWeavers.

[GPL-3.0](LICENSE) · [Crediti upstream](README.upstream.md#credits)
