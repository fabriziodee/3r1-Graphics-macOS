# Shared initialization for Setup.command and Play.command (macOS Bash 3.2).
fail() {
    printf 'Graphics V5: %s\n' "$*" >&2
    exit 1
}

# Discover a consolidated local layout only without explicit path overrides.
GRAPHICS_REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GRAPHICS_LOCAL_RUNTIME="$GRAPHICS_REPO_ROOT/work/runtime"
if [ -z "${GRAPHICS_V5_HOME:-}" ] &&
   [ -z "${GRAPHICS_V5_BOTTLES:-}" ] &&
   [ -z "${GRAPHICS_V5_CROSSOVER_APP:-}" ] &&
   { [ -d "$GRAPHICS_LOCAL_RUNTIME/profile-macos-perf-wave13" ] ||
     [ -d "$GRAPHICS_LOCAL_RUNTIME/profile-macos-perf-wave14" ]; }; then
    GRAPHICS_V5_HOME="$GRAPHICS_LOCAL_RUNTIME/profile"
    if [ -d "$GRAPHICS_LOCAL_RUNTIME/bottles" ]; then
        GRAPHICS_V5_BOTTLES="$GRAPHICS_LOCAL_RUNTIME/bottles"
    fi
    if [ -d "$GRAPHICS_LOCAL_RUNTIME/CrossOver-GPTK4.app" ]; then
        GRAPHICS_V5_CROSSOVER_APP="$GRAPHICS_LOCAL_RUNTIME/CrossOver-GPTK4.app"
    fi
    if [ -x "$GRAPHICS_LOCAL_RUNTIME/fastwine/bin/wineserver" ]; then
        export GRAPHICS_V5_FAST_SERVER=${GRAPHICS_V5_FAST_SERVER:-"$GRAPHICS_LOCAL_RUNTIME/fastwine/bin/wineserver"}
    fi
fi

STATE=${GRAPHICS_V5_HOME:-"$HOME/Library/Application Support/3r1/Graphics-V5"}
BOTTLES=${GRAPHICS_V5_BOTTLES:-"$HOME/Library/Application Support/CrossOver/Bottles"}
if [ -n "${GRAPHICS_V5_CROSSOVER_APP:-}" ]; then
    CX_APP=$GRAPHICS_V5_CROSSOVER_APP
elif [ -d "/Applications/CrossOver.app" ]; then
    CX_APP=/Applications/CrossOver.app
else
    CX_APP="$HOME/Applications/CrossOver.app"
fi
CX_ROOT="$CX_APP/Contents/SharedSupport/CrossOver"
WINE="$CX_ROOT/bin/wine"
BIN="$STATE/bin"
PIN=d28238f9da092b4d6a851de01ff5191cfaf295c1
UPSTREAM=https://github.com/Ahmet-Dedeler/VIctory.git

validate_inputs() {
    case "$STATE:$BOTTLES:$CX_APP:$GAME_DIR" in
        *$'\n'*|*$'\r'*) fail 'I percorsi devono stare su una sola riga.' ;;
    esac
    case "$STATE" in /*) ;; *) fail 'GRAPHICS_V5_HOME deve essere un percorso assoluto.' ;; esac
    case "$BOTTLES" in /*) ;; *) fail 'GRAPHICS_V5_BOTTLES deve essere un percorso assoluto.' ;; esac
    case "$CX_APP" in /*) ;; *) fail 'GRAPHICS_V5_CROSSOVER_APP deve essere un percorso assoluto.' ;; esac
    case "$GAME_DIR" in /*) ;; *) fail 'Indica il percorso assoluto della cartella del gioco.' ;; esac
    case "$BOTTLE" in ''|.|..|*/*|*\\*|*$'\n'*|*$'\r'*) fail 'Nome bottle non valido.' ;; esac
    [ -f "$GAME_DIR/game_scarlett_master.exe" ] || fail "Eseguibile del gioco assente in $GAME_DIR."
    [ -x "$WINE" ] || fail "CrossOver non trovato in $CX_APP."
    [ -d "$BOTTLES/$BOTTLE/drive_c" ] || fail "Crea la bottle a 64 bit '$BOTTLE' in CrossOver."
}

select_d3dmetal() {
    GPTK_OVERLAY_CX_ROOT=${GRAPHICS_V5_GPTK_CX_ROOT:-}
    if [ -n "$GPTK_OVERLAY_CX_ROOT" ]; then
        case "$GPTK_OVERLAY_CX_ROOT" in
            *$'\n'*|*$'\r'*) fail 'GRAPHICS_V5_GPTK_CX_ROOT deve stare su una sola riga.' ;;
            /*) ;;
            *) fail 'GRAPHICS_V5_GPTK_CX_ROOT deve essere un percorso assoluto.' ;;
        esac
        [ -f "$GPTK_OVERLAY_CX_ROOT/lib64/apple_gptk/external/libd3dshared.dylib" ] &&
        [ -f "$GPTK_OVERLAY_CX_ROOT/lib64/apple_gptk/external/D3DMetal.framework/Resources/Info.plist" ] ||
            fail "Overlay D3DMetal incompleto: $GPTK_OVERLAY_CX_ROOT."
    elif [ "${GRAPHICS_V5_USE_STOCK_D3DM:-0}" != "1" ]; then
        local DEFAULT_GPTK_OVERLAY="$(dirname "$STATE")/cxroot-gptk4"
        if [ -f "$DEFAULT_GPTK_OVERLAY/lib64/apple_gptk/external/libd3dshared.dylib" ] &&
           [ -f "$DEFAULT_GPTK_OVERLAY/lib64/apple_gptk/external/D3DMetal.framework/Resources/Info.plist" ]; then
            GPTK_OVERLAY_CX_ROOT=$DEFAULT_GPTK_OVERLAY
        fi
    fi
    # Detect the selected backend, not the bundled backend when an overlay is active.
    D3DM_ROOT=${GPTK_OVERLAY_CX_ROOT:-$CX_ROOT}
    local D3DM_PLIST="$D3DM_ROOT/lib64/apple_gptk/external/D3DMetal.framework/Resources/Info.plist"
    # PlistBuddy prints "File Doesn't Exist, Will Create: <path>" on stdout for a missing file: read only an existing
    # plist and keep only a value that looks like a version, so a missing one is "unknown" rather than that message.
    D3DM_VER=
    [ ! -f "$D3DM_PLIST" ] || D3DM_VER=$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$D3DM_PLIST" 2>/dev/null || printf '')
    case "$D3DM_VER" in [0-9]*) ;; *) D3DM_VER= ;; esac
    D3DM_IS_4=0
    case "$D3DM_VER" in 4|4.*) D3DM_IS_4=1 ;; esac
    if [ "$1" -eq 1 ]; then
        [ "$D3DM_IS_4" -eq 1 ] || fail "D3DMetal 4 richiesto, rilevato ${D3DM_VER:-sconosciuto} in $D3DM_ROOT."
        [ -r "$D3DM_ROOT/lib64/apple_gptk/external/D3DMetal.framework/D3DMetal" ] &&
            [ -r "$D3DM_ROOT/lib64/apple_gptk/external/libd3dshared.dylib" ] ||
            fail "Installazione D3DMetal 4 incompleta: $D3DM_ROOT."
    fi
}

read_runtime() {
    [ -f "$BIN/runtime.sha256" ] || fail 'Installazione mancante. Esegui Setup.command.'
    (cd "$BIN" && /usr/bin/shasum -a 256 -c runtime.sha256 >/dev/null) ||
        fail 'Il controllo di integrità del runtime è fallito. Ripristina i file originali o prepara una nuova cartella con GRAPHICS_V5_HOME.'
}

PATCHES="docs/graphics-v5-v4-base.patch docs/graphics-v5-xor-water-recovery.patch"

# Keep experimental builds, settings, logs and caches separate from the baseline.
select_runtime_profile() {
    if [ "$1" -eq 1 ]; then
        STATE="${STATE}-macos-perf"
        BIN="$STATE/bin"
        PATCHES="$PATCHES docs/graphics-v5-rosetta-wide-stores.patch docs/graphics-v5-macos-perf.patch"
        if [ "${2:-0}" -eq 1 ] || [ "${3:-0}" -eq 1 ]; then
            STATE="${STATE}-wave13"
            BIN="$STATE/bin"
            PATCHES="$PATCHES docs/graphics-v5-wave13-correctness.patch"
        fi
        if [ "${3:-0}" -eq 1 ]; then
            STATE="${STATE%-wave13}-wave14"
            BIN="$STATE/bin"
            PATCHES="$PATCHES docs/graphics-wave14.1-scheduler.patch docs/graphics-wave13.9.2-scheduler.patch"
            PATCHES="$PATCHES docs/graphics-wave13.9.3-adaptive-budget.patch docs/graphics-wave13.9.4-fence-wait.patch"
            PATCHES="$PATCHES docs/graphics-wave13.9.5-alias-textures.patch docs/graphics-wave14-warm-summary.patch"
        fi
    fi
}

# rustflags_record VALUE: what a manifest says about RUSTFLAGS. Never the value itself, which can hold private
# paths or newlines: "(none)" or its SHA-256, so two builds can still be told apart.
rustflags_record() {
    if [ -z "$1" ]; then
        printf '(none)'
    else
        printf 'set, value not recorded, sha256 %s' "$(printf '%s' "$1" | /usr/bin/env shasum -a 256 | cut -d' ' -f1)"
    fi
}

# write_build_manifest OUT ROOT EXE FLAGS_RECORD: sanitized build metadata, no paths of the user or the game.
# The pinned revision, the patches in the order they are applied with their SHA-256, the tool versions, the
# build command, a description of the flags (FLAGS_RECORD: never raw RUSTFLAGS; see rustflags_record) and the
# SHA-256 of the unstripped executable it describes.
write_build_manifest() {
    local out=$1 root=$2 exe=$3 flags=$4 patch
    case "$flags" in *$'\n'*|*$'\r'*) fail 'The flags record must be one line.' ;; esac
    {
        printf 'format: graphics-v5-build-manifest 1\n'
        printf 'upstream: %s\n' "$UPSTREAM"
        printf 'revision: %s\n' "$PIN"
        for patch in $PATCHES; do
            printf 'patch: %s %s\n' "$(/usr/bin/shasum -a 256 "$root/$patch" | cut -d' ' -f1)" "$patch"
        done
        printf 'rustc: %s\n' "$(rustup run 1.98.1 rustc -V)"
        printf 'rustc-host: %s\n' "$(rustup run 1.98.1 rustc -vV | sed -n 's/^host: //p')"
        printf 'cargo: %s\n' "$(rustup run 1.98.1 cargo -V)"
        printf 'linker: %s\n' "$(x86_64-w64-mingw32-gcc --version | head -n 1)"
        printf 'binutils: %s\n' "$(x86_64-w64-mingw32-ld --version | head -n 1)"
        printf 'build: cargo build --release --locked --target x86_64-pc-windows-gnu -p victory\n'
        printf 'profile.release: debug = "line-tables-only" (upstream Cargo.toml)\n'
        printf 'rustflags: %s\n' "${flags:-(none)}"
        printf 'victory.exe: %s\n' "$(/usr/bin/shasum -a 256 "$exe" | cut -d' ' -f1)"
    } > "$out"
}

validate_fastwine() {
    [ -n "$FAST_SERVER" ] || return 0
    case "$FAST_SERVER" in
        *$'\n'*|*$'\r'*) fail 'Il percorso FastWine deve stare su una riga.' ;;
        /*) ;;
        *) fail 'Il percorso FastWine deve essere assoluto.' ;;
    esac
    [ -x "$FAST_SERVER" ] || fail "FastWine non eseguibile: $FAST_SERVER."
    local cx_version
    cx_version=$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$CX_APP/Contents/Info.plist" 2>/dev/null) ||
        fail 'Versione CrossOver non leggibile.'
    case "$cx_version" in 26.3|26.3.*) ;; *) fail 'FastWine richiede CrossOver 26.3.' ;; esac
}
