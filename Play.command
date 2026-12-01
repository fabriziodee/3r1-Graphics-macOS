#!/bin/bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")" && pwd -P)
source "$ROOT/scripts/graphics-v5-common.sh"
BUDGET=70
BUDGET_EXPLICIT=0
M1_UMA=0
CHECK=0
MACOS_PERF=0
FAST_SERVER=${GRAPHICS_V5_FAST_SERVER:-}
while [ "$#" -gt 0 ]; do
    case "$1" in
        --texture-budget)
            [ "$#" -ge 2 ] || fail 'Indica 70 o 55.'
            BUDGET=$2; BUDGET_EXPLICIT=1; shift 2 ;;
        --fast-server)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail 'Indica il percorso al wineserver.'
            FAST_SERVER=$2; shift 2 ;;
        --macos-perf) MACOS_PERF=1; shift ;;
        --m1-uma) M1_UMA=1; shift ;;
        --check) CHECK=1; shift ;;
        --help|-h)
            printf 'Uso: ./Play.command [--texture-budget 70|55] [--fast-server /percorso/wineserver] [--macos-perf] [--m1-uma] [--check]\n'
            exit 0 ;;
        *) fail "Opzione sconosciuta: $1. Usa --help." ;;
    esac
done
if [ "$M1_UMA" -eq 1 ]; then
    [ "$MACOS_PERF" -eq 1 ] || fail "--m1-uma richiede --macos-perf."
    [ "$BUDGET_EXPLICIT" -eq 1 ] || BUDGET=55
    source "$ROOT/scripts/m1-uma-profile.sh"
fi
select_runtime_profile "$MACOS_PERF"
case "$BUDGET" in 70|55) ;; *) fail 'Il budget texture deve essere 70 o 55.' ;; esac
[ -f "$STATE/settings" ] || fail 'Prima esegui Setup.command.'
{
    IFS= read -r GAME_DIR
    IFS= read -r BOTTLE &&
        { IFS= read -r SAVED_FAST_SERVER || SAVED_FAST_SERVER=; }
} < "$STATE/settings" || fail 'Configurazione incompleta. Riesegui Setup.command.'
FAST_SERVER=${FAST_SERVER:-$SAVED_FAST_SERVER}
validate_inputs
read_runtime
validate_fastwine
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
    DEFAULT_GPTK_OVERLAY="$(dirname "$STATE")/cxroot-gptk4"
    if [ -f "$DEFAULT_GPTK_OVERLAY/lib64/apple_gptk/external/libd3dshared.dylib" ] &&
       [ -f "$DEFAULT_GPTK_OVERLAY/lib64/apple_gptk/external/D3DMetal.framework/Resources/Info.plist" ]; then
        GPTK_OVERLAY_CX_ROOT=$DEFAULT_GPTK_OVERLAY
    fi
fi
# Detect the selected backend, not the bundled backend when an overlay is active.
D3DM_ROOT=${GPTK_OVERLAY_CX_ROOT:-$CX_ROOT}
D3DM_PLIST="$D3DM_ROOT/lib64/apple_gptk/external/D3DMetal.framework/Resources/Info.plist"
D3DM_VER=$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$D3DM_PLIST" 2>/dev/null || printf '')
D3DM_IS_3=0
case "$D3DM_VER" in 3|3.*) D3DM_IS_3=1 ;; esac
BACKEND_LABEL=${D3DM_VER:-unknown}
if [ -n "$GPTK_OVERLAY_CX_ROOT" ]; then BACKEND_LABEL="$BACKEND_LABEL (overlay)"; fi
if [ "$D3DM_IS_3" -eq 1 ]; then BACKEND_LABEL="$BACKEND_LABEL (compat mode)"; fi
printf 'Graphics V5 | bottle %s | D3DMetal %s | 1920x1080 | render 50%% | texture %s%%\n' "$BOTTLE" "$BACKEND_LABEL" "$BUDGET"
if [ "$M1_UMA" -eq 1 ]; then printf "%s\n" "M1 UMA candidate: ON"; fi
[ "$CHECK" -eq 0 ] || exit 0

umask 077
mkdir -p "$STATE/cache" "$STATE/data" "$STATE/logs"
lock="$STATE/session.lock"
mkdir "$lock" 2>/dev/null || fail "Una sessione è già aperta, oppure è rimasto $lock dopo un arresto forzato."
trap 'rmdir "$lock"' EXIT
log=$(mktemp "$STATE/logs/graphics-v5-$(date +%Y%m%d-%H%M%S).XXXXXXXX")
printf 'Log: %s\n' "$log"

# Ignore inherited profile overrides so the published settings are reproducible.
for key in ${!VICTORY_@}; do unset "$key"; done
unset D3DM_ENABLE_METALFX
export CX_ROOT CX_BOTTLE_PATH="$BOTTLES" WINEPREFIX="$BOTTLES/$BOTTLE"
export ROSETTA_ADVERTISE_AVX=1 RUST_MIN_STACK=8388608 WINEDEBUG=-all
export WINEDLLOVERRIDES='mscoree,mshtml=;winedbg.exe=d;d3d12,d3d12core,dxgi=b;dxcompiler,dxil=n,b'
export VICTORY_GAME_DIR="Z:$GAME_DIR" VICTORY_CACHE_DIR="Z:$STATE/cache" VICTORY_DATA_DIR="Z:$STATE/data"
export VICTORY_CONSOLE=series-s VICTORY_RESOLUTION=1920x1080 VICTORY_DISPLAY_MODE=1920x1080
export VICTORY_RENDER_SCALE=0.5 VICTORY_TEXTURE_ROOM_PERCENT="$BUDGET" VICTORY_OWN_UPSCALER=1
export VICTORY_ALIAS=1 VICTORY_ALIAS_POOL=1 VICTORY_ALIAS_TILES=1 VICTORY_WAVE_PAIRS=1
export VICTORY_PER_VERTEX_SOLVED=0 VICTORY_LAND_ECHO=0
if [ "$D3DM_IS_3" -eq 1 ]; then
    # Bundled D3DMetal 3.0 hangs the host GPU fence on primitive-varying / center-linked mesh shaders.
    export D3DM_MTL4=0 VICTORY_MAC_PRIMITIVE_VARYINGS=0 VICTORY_PER_VERTEX_CENTER=0
else
    export D3DM_MTL4=1 VICTORY_MAC_PRIMITIVE_VARYINGS=1
fi
export VICTORY_AMBIENT=1 VICTORY_AUDIO_DOWNMIX=1 VICTORY_INDIRECT_BATCH=1 VICTORY_MAP_THREADS=8
export VICTORY_JOIN_COPIES=1 VICTORY_PIPELINE_BOOK=0 VICTORY_LOG=info
if [ "$MACOS_PERF" -eq 1 ]; then
    export VICTORY_WAIT_RESIDENT=0 VICTORY_TEXTURE_NO_WAIT=1 VICTORY_WIDE_SPIN=150
    export VICTORY_INDIRECT_BATCH=2 VICTORY_LIST_FAST=1 VICTORY_PIPELINE_EVERY_DRAW=0
    export VICTORY_THIN=1 VICTORY_THIN_MAC=1 VICTORY_THIN_THREADS=10
    export VICTORY_LATE_WAIT_LISTS=1024 VICTORY_HEAP_SYNC_EARLY=0 VICTORY_EARLY_TEXTURES_MS=2
fi

if [ "$M1_UMA" -eq 1 ]; then
    m1_uma_profile
    m1_uma_report | tee -a "$log"
fi

if [ -n "$FAST_SERVER" ]; then
    # A standalone wineserver needs its own relative share/wine/nls tree.
    # Repair missing NLS data in a private copy; never edit the original binary
    # or the selected CrossOver installation. Reuse a verified copy on later runs.
    if [ ! -r "$(dirname "$FAST_SERVER")/../share/wine/nls/l_intl.nls" ]; then
        nls_source="$CX_ROOT/share/wine"
        [ -r "$nls_source/nls/l_intl.nls" ] ||
            fail "Dati NLS mancanti nel CrossOver selezionato: $nls_source/nls/l_intl.nls"
        fast_hash=$(/usr/bin/shasum -a 256 "$FAST_SERVER" | cut -d ' ' -f1)
        nls_key=$(printf '%s\n%s\n' "$fast_hash" "$nls_source" | /usr/bin/shasum -a 256 | cut -d ' ' -f1)
        fast_copy="$STATE/fastwine-nls-$nls_key"
        if [ ! -e "$fast_copy" ] && [ ! -L "$fast_copy" ]; then
            mkdir "$fast_copy"
            mkdir "$fast_copy/bin" "$fast_copy/share"
            cp -p "$FAST_SERVER" "$fast_copy/bin/wineserver"
            ln -s "$nls_source" "$fast_copy/share/wine"
        fi
        [ ! -L "$fast_copy" ] &&
        [ ! -L "$fast_copy/bin" ] &&
        [ ! -L "$fast_copy/bin/wineserver" ] &&
        [ -x "$fast_copy/bin/wineserver" ] &&
        [ -r "$fast_copy/share/wine/nls/l_intl.nls" ] &&
        [ "$(readlink "$fast_copy/share/wine")" = "$nls_source" ] &&
        [ "$(/usr/bin/shasum -a 256 "$fast_copy/bin/wineserver" | cut -d ' ' -f1)" = "$fast_hash" ] ||
            fail "Copia FastWine NLS non valida: $fast_copy"
        FAST_SERVER="$fast_copy/bin/wineserver"
        printf 'FastWine NLS: isolated copy ready.\n' | tee -a "$log"
    fi
    # lsof can miss a running FastWine executable on macOS. Match the exact
    # executable path and current UID instead of matching a process name.
    fastwine_running() {
        /bin/ps -axww -o uid=,comm= | /usr/bin/awk -v uid="$(id -u)" -v path="$FAST_SERVER" '
            $1 == uid {
                sub(/^[[:space:]]*[0-9]+[[:space:]]+/, "")
                if ($0 == path) found=1
            }
            END { exit !found }'
    }
    # Start the patched server before the bottle loads a Windows process.
    if ! fastwine_running; then
        "$WINE" --bottle "$BOTTLE" --no-update --ux-app "$FAST_SERVER" -p >> "$log" 2>&1 < /dev/null &
        for attempt in 1 2 3 4 5 6 7 8 9 10; do
            fastwine_running && break
            sleep 1
        done
    fi
    if ! fastwine_running; then
        if /usr/bin/grep -Fq 'failed to load l_intl.nls' "$log"; then
            fail "FastWine non trova i dati NLS. Verifica ../share/wine/nls/l_intl.nls rispetto al suo binario e il collegamento share/wine verso il CrossOver selezionato. Log: $log"
        fi
        fail "FastWine non rilevato. Chiudi i programmi nella bottle e controlla il log: $log"
    fi
    printf 'FastWine executable process detected (path + UID).\n'
fi

cd "$BIN"
if [ -n "$GPTK_OVERLAY_CX_ROOT" ]; then
    export CX_ENV="CX_ROOT=\"$GPTK_OVERLAY_CX_ROOT\" CX_APPLEGPTK_LIBD3DSHARED_PATH=\"$GPTK_OVERLAY_CX_ROOT/lib64/apple_gptk/external/libd3dshared.dylib\""
fi
/usr/bin/caffeinate -dim "$WINE" --bottle "$BOTTLE" --no-update --cx-app \
    "Z:$BIN/victory.exe" run "Z:$GAME_DIR/game_scarlett_master.exe" --console series-s --execute >> "$log" 2>&1
