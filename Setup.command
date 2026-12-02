#!/bin/bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")" && pwd -P)
source "$ROOT/scripts/graphics-v5-common.sh"

usage() {
    cat <<'USAGE'
Uso: ./Setup.command --game-dir "/percorso/gioco" --dxc-dir "/percorso/DXC/bin/x64" [--bottle GraphicsV5] [--fast-server /percorso/wineserver]
     ./Setup.command [--source-repo "/checkout/VIctory"] [--offline] [--macos-perf [--retirement-baseline]]
Senza i percorsi, il setup li chiede nel Terminale. --offline richiede sorgente locale e dipendenze Cargo già in cache.
--macos-perf applica anche le patch opzionali Rosetta wide-stores e profilo Wave 12 per Apple Silicon.
--retirement-baseline mantiene la coda FIFO originale per il confronto e richiede un GRAPHICS_V5_HOME separato.
USAGE
}

GAME_DIR=
DXC_DIR=
BOTTLE=GraphicsV5
FAST_SERVER=${GRAPHICS_V5_FAST_SERVER:-}
SOURCE_REPO=$UPSTREAM
OFFLINE=()
MACOS_PERF=0
RETIREMENT_BASELINE=0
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
        --macos-perf) MACOS_PERF=1; shift ;;
        --retirement-baseline) RETIREMENT_BASELINE=1; shift ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Opzione sconosciuta: $1. Usa --help." ;;
    esac
done
if [ "$RETIREMENT_BASELINE" -eq 1 ]; then
    [ "$MACOS_PERF" -eq 1 ] || fail '--retirement-baseline richiede --macos-perf.'
    [ -n "${GRAPHICS_V5_HOME:-}" ] || fail 'Indica un GRAPHICS_V5_HOME separato per la baseline FIFO.'
fi
select_runtime_profile "$MACOS_PERF" "$RETIREMENT_BASELINE"
if [ -z "$GAME_DIR" ]; then
    [ -t 0 ] || fail 'Indica --game-dir.'
    read -r -p 'Percorso assoluto della cartella del gioco: ' GAME_DIR
fi
validate_inputs
validate_fastwine

umask 077
mkdir -p "$STATE"
if [ -e "$BIN" ]; then
    read_runtime
    if [ "$RETIREMENT_BASELINE" -eq 1 ]; then
        if ! runtime_has_patch docs/graphics-johnny-memory-telemetry.patch ||
            runtime_has_patch docs/graphics-wave12-retirement.patch; then
            fail 'Il runtime esistente non è la baseline FIFO. Scegli un altro GRAPHICS_V5_HOME.'
        fi
    elif [ "$MACOS_PERF" -eq 1 ] &&
        runtime_has_patch docs/graphics-johnny-memory-telemetry.patch &&
        ! runtime_has_patch docs/graphics-wave12-retirement.patch; then
        fail 'Il runtime esistente è la baseline FIFO. Scegli un altro GRAPHICS_V5_HOME per la patch di rilascio.'
    fi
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
    git -C "$build" fetch --quiet --depth=1 -- "$SOURCE_REPO" "$PIN" ||
        fail "Impossibile recuperare la revisione VIctory $PIN. Indica un checkout locale che la contiene con --source-repo."
    git -C "$build" checkout --quiet --detach "$PIN"
    # Apply in order: later patches may depend on earlier changes.
    for patch in $PATCHES; do
        git -C "$build" apply --check --whitespace=error "$ROOT/$patch"
        git -C "$build" apply --whitespace=error "$ROOT/$patch"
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

    staged_bin="$build/${BIN##*/}"
    mkdir "$staged_bin"
    cp "$build/target/x86_64-pc-windows-gnu/release/victory.exe" "$DXC_DIR/dxcompiler.dll" "$DXC_DIR/dxil.dll" "$staged_bin/"
    (cd "$staged_bin" && /usr/bin/shasum -a 256 victory.exe dxcompiler.dll dxil.dll > runtime.sha256)
    # Metadata beside the runtime, not part of runtime.sha256: the integrity check is unchanged.
    write_build_manifest "$staged_bin/build-manifest.txt" "$ROOT" "$staged_bin/victory.exe" \
        "$(rustflags_record "${RUSTFLAGS:-}")"
    [ ! -e "$BIN" ] || fail "Una seconda installazione ha già creato $BIN."
    /bin/mv -n "$staged_bin" "$STATE"
    [ ! -e "$staged_bin" ] || fail "Installazione concorrente rilevata."
    read_runtime
fi

settings=$(mktemp "$STATE/settings.XXXXXXXX")
printf '%s\n%s\n%s\n' "$GAME_DIR" "$BOTTLE" "$FAST_SERVER" > "$settings"
/bin/mv -f "$settings" "$STATE/settings"
if [ "$MACOS_PERF" -eq 1 ]; then
    printf 'Graphics V5 Wave 12 pronto. Esegui bash Play.command --macos-perf --check.\n'
else
    printf 'Graphics V5 pronto. Apri Play.command oppure esegui ./Play.command --check.\n'
fi
