#!/bin/bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")" && pwd -P)
source "$ROOT/scripts/graphics-v5-common.sh"

usage() {
    cat <<'USAGE'
Uso: ./Setup.command --game-dir "/percorso/gioco" --dxc-dir "/percorso/DXC/bin/x64" [--bottle GraphicsV5] [--fast-server /percorso/wineserver]
     ./Setup.command [--source-repo "/checkout/VIctory"] [--offline] [--macos-perf | --wave13 | --wave14] [--require-gptk4]
Senza i percorsi, il setup li chiede nel Terminale. --offline richiede sorgente locale e dipendenze Cargo già in cache.
--macos-perf applica anche le patch opzionali Rosetta wide-stores e ottimizzazioni CPU/UMA Apple Silicon.
--wave13 crea un runtime sperimentale separato con le correzioni di sincronizzazione.
--wave14 crea un profilo separato con gli aggiornamenti fino a Wave 14.1.
--require-gptk4 verifica D3DMetal 4 prima di compilare o salvare la configurazione.
USAGE
}

GAME_DIR=
DXC_DIR=
BOTTLE=GraphicsV5
FAST_SERVER=${GRAPHICS_V5_FAST_SERVER:-}
SOURCE_REPO=$UPSTREAM
OFFLINE=()
MACOS_PERF=0
WAVE13=0
WAVE14=0
REQUIRE_GPTK4=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --game-dir|--dxc-dir|--bottle|--source-repo|--fast-server)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail "Valore mancante per $1."
            case "$1" in
                --game-dir) GAME_DIR=$2 ;;
                --dxc-dir) DXC_DIR=$2 ;;
                --bottle) BOTTLE=$2 ;;
                --source-repo) SOURCE_REPO=$2 ;;
                --fast-server) FAST_SERVER=$2 ;;
            esac
            shift 2 ;;
        --offline) OFFLINE=(--offline); shift ;;
        --wave14) MACOS_PERF=1; WAVE14=1; shift ;;
        --wave13) MACOS_PERF=1; WAVE13=1; shift ;;
        --macos-perf) MACOS_PERF=1; shift ;;
        --require-gptk4) REQUIRE_GPTK4=1; shift ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Opzione sconosciuta: $1. Usa --help." ;;
    esac
done
if [ "$WAVE13" -eq 1 ] && [ "$WAVE14" -eq 1 ]; then
    fail 'Scegli un solo profilo tra --wave13 e --wave14.'
fi
select_runtime_profile "$MACOS_PERF" "$WAVE13" "$WAVE14"
if [ -z "$GAME_DIR" ]; then
    [ -t 0 ] || fail 'Indica --game-dir.'
    read -r -p 'Percorso assoluto della cartella del gioco: ' GAME_DIR
fi
validate_inputs
validate_fastwine
if [ "$REQUIRE_GPTK4" -eq 1 ]; then
    select_d3dmetal "$REQUIRE_GPTK4"
fi

umask 077
mkdir -p "$STATE"
if [ -e "$BIN" ]; then
    read_runtime
else
    if [ -z "$DXC_DIR" ]; then
        [ -t 0 ] || fail 'Indica --dxc-dir.'
        read -r -p 'Cartella bin/x64 di DirectX Shader Compiler: ' DXC_DIR
    fi
    for dll in dxcompiler.dll dxil.dll; do
        [ -f "$DXC_DIR/$dll" ] || fail "$dll assente in $DXC_DIR."
        /usr/bin/file -b "$DXC_DIR/$dll" | /usr/bin/grep -Eq 'PE32\+.*x86-64' ||
            fail "$dll deve essere la versione Windows x64."
    done
    # Finder and non-interactive shells may omit Cargo and Homebrew's keg-only rustup.
    export PATH="$PATH:$HOME/.cargo/bin:/opt/homebrew/bin:/opt/homebrew/opt/rustup/bin"
    command -v rustup >/dev/null || fail 'Rustup non trovato. Installa rustup (brew install rustup) o aggiungilo al PATH.'
    command -v x86_64-w64-mingw32-gcc >/dev/null || fail 'Installa mingw-w64 con Homebrew.'
    export CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=$(command -v x86_64-w64-mingw32-gcc)
    if [ "${OFFLINE[0]:-}" = --offline ]; then
        [ -d "$SOURCE_REPO" ] || fail 'Usa --source-repo con un checkout locale per --offline.'
    fi

    build=$(mktemp -d "$STATE/build.XXXXXXXX")
    printf 'Build e log: %s\n' "$build"
    git -C "$build" init --quiet
    git -C "$build" fetch --quiet --depth=1 -- "$SOURCE_REPO" "$PIN"
    git -C "$build" checkout --quiet --detach "$PIN"
    # Apply in order: later patches may depend on earlier changes.
    for patch in $PATCHES; do
        git -C "$build" apply --check "$ROOT/$patch"
        git -C "$build" apply "$ROOT/$patch"
    done
    if [ "${OFFLINE[0]:-}" = --offline ]; then
        rustup target list --installed --toolchain 1.98.1 | grep -qx x86_64-pc-windows-gnu ||
            fail 'Installa prima il target x86_64-pc-windows-gnu per Rust 1.98.1.'
    else
        rustup toolchain install 1.98.1 --profile minimal --target x86_64-pc-windows-gnu
    fi
    (
        cd "$build"
        rustup run 1.98.1 cargo build --release --locked "${OFFLINE[@]:+${OFFLINE[@]}}" \
            --target-dir "$build/target" --target x86_64-pc-windows-gnu -p victory
    ) 2>&1 | tee "$build/build.log"

    mkdir "$build/bin"
    cp "$build/target/x86_64-pc-windows-gnu/release/victory.exe" "$DXC_DIR/dxcompiler.dll" "$DXC_DIR/dxil.dll" "$build/bin/"
    (cd "$build/bin" && /usr/bin/shasum -a 256 victory.exe dxcompiler.dll dxil.dll > runtime.sha256)
    # Metadata beside the runtime, not part of runtime.sha256: the integrity check is unchanged.
    write_build_manifest "$build/bin/build-manifest.txt" "$ROOT" "$build/bin/victory.exe" \
        "$(rustflags_record "${RUSTFLAGS:-}")"
    [ ! -e "$BIN" ] || fail "Una seconda installazione ha già creato $BIN."
    /bin/mv -n "$build/bin" "$STATE"
    [ ! -e "$build/bin" ] || fail "Installazione concorrente rilevata."
    read_runtime
fi

settings=$(mktemp "$STATE/settings.XXXXXXXX")
{
    printf '%s\n%s\n%s\n' "$GAME_DIR" "$BOTTLE" "$FAST_SERVER"
    if [ "$REQUIRE_GPTK4" -eq 1 ]; then printf 'require-gptk4\n'; fi
} > "$settings"
/bin/mv -f "$settings" "$STATE/settings"
if [ "$WAVE14" -eq 1 ]; then
    printf 'Graphics V5 Wave 14 pronto. Esegui bash Play.command --wave14 --check.\n'
elif [ "$WAVE13" -eq 1 ]; then
    printf 'Graphics V5 Wave 13 pronto. Esegui bash Play.command --wave13 --check.\n'
elif [ "$MACOS_PERF" -eq 1 ]; then
    printf 'Graphics V5 macOS perf pronto. Esegui bash Play.command --macos-perf --check.\n'
else
    printf 'Graphics V5 pronto. Apri Play.command oppure esegui ./Play.command --check.\n'
fi
