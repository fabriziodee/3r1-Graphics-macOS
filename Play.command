#!/bin/bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")" && pwd -P)
source "$ROOT/scripts/graphics-v5-common.sh"
BUDGET=70
CONSOLE=series-s
RESOLUTION=1920x1080
RENDER_SCALE=0.5
METALFX=0
SHARP=0
TELETUBBY=off
TELETUBBY_CLEARED=0
PERF_OPTS_USED=0
CHECK=0
MACOS_PERF=0
WAVE13=0
WAVE14=0
PIPELINE_BOOK=0
WARM_USED=0
REQUIRE_GPTK4=0
FAST_SERVER=${GRAPHICS_V5_FAST_SERVER:-}
while [ "$#" -gt 0 ]; do
    case "$1" in
        --sharp-30)
            MACOS_PERF=1; CONSOLE=series-s; RESOLUTION=1920x1080; RENDER_SCALE=0.67; BUDGET=70; METALFX=1; SHARP=0.35; shift ;;
        --quality-1440p)
            MACOS_PERF=1; CONSOLE=series-x; RESOLUTION=2560x1440; RENDER_SCALE=0.5; BUDGET=85; METALFX=1; SHARP=0.2; shift ;;
        --quality-4k)
            MACOS_PERF=1; CONSOLE=series-x; RESOLUTION=3840x2160; RENDER_SCALE=0.4; BUDGET=85; METALFX=1; SHARP=0.2; shift ;;
        --console)
            [ "$#" -ge 2 ] || fail 'Indica series-s o series-x.'
            CONSOLE=$2; PERF_OPTS_USED=1; shift 2 ;;
        --resolution)
            [ "$#" -ge 2 ] || fail 'Indica 1920x1080, 2560x1440 o 3840x2160.'
            RESOLUTION=$2; PERF_OPTS_USED=1; shift 2 ;;
        --render-scale)
            [ "$#" -ge 2 ] || fail 'Indica 0.35, 0.4, 0.5 o 0.67.'
            RENDER_SCALE=$2; PERF_OPTS_USED=1; shift 2 ;;
        --texture-budget)
            [ "$#" -ge 2 ] || fail 'Indica 85, 70 o 55.'
            BUDGET=$2; shift 2 ;;
        --metalfx)
            [ "$#" -ge 2 ] || fail 'Indica 0 o 1 per --metalfx.'
            METALFX=$2; PERF_OPTS_USED=1; shift 2 ;;
        --sharp)
            [ "$#" -ge 2 ] || fail 'Indica un valore tra 0.0 e 1.0 per --sharp.'
            SHARP=$2; PERF_OPTS_USED=1; shift 2 ;;
        --teletubby)
            if [ "$#" -ge 2 ] && [ "${2#-}" = "$2" ]; then
                TELETUBBY=$2; shift 2
            else
                TELETUBBY=purple; shift
            fi
            case "$TELETUBBY" in
                off|0|'') TELETUBBY=off; TELETUBBY_CLEARED=1 ;;
                *) PERF_OPTS_USED=1; TELETUBBY_CLEARED=0 ;;
            esac ;;
        --fast-server)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail 'Indica il percorso al wineserver.'
            FAST_SERVER=$2; shift 2 ;;
        --pipeline-book) PIPELINE_BOOK=1; shift ;;
        --warm-used) WARM_USED=1; shift ;;
        --wave14) MACOS_PERF=1; WAVE14=1; shift ;;
        --wave13) MACOS_PERF=1; WAVE13=1; shift ;;
        --macos-perf) MACOS_PERF=1; shift ;;
        --require-gptk4) REQUIRE_GPTK4=1; shift ;;
        --check) CHECK=1; shift ;;
        --help|-h)
            printf 'Uso: ./Play.command [--texture-budget 70|55] [--fast-server /percorso/wineserver] [--macos-perf [--sharp-30 | --quality-1440p | --quality-4k] [--console series-s|series-x] [--resolution 1920x1080|2560x1440|3840x2160] [--render-scale 0.35|0.4|0.5|0.67] [--texture-budget 85|70|55] [--metalfx 0|1] [--sharp 0.0..1.0] [--teletubby [purple|green|yellow|red|duo|off]]] [--wave13 | --wave14 [--pipeline-book | --warm-used]] [--require-gptk4] [--check]\n'
            exit 0 ;;
        *) fail "Opzione sconosciuta: $1. Usa --help." ;;
    esac
done
if [ "$MACOS_PERF" -eq 0 ] && { [ "$PERF_OPTS_USED" -eq 1 ] || [ "$BUDGET" = "85" ]; }; then
    fail 'Le opzioni --console, --resolution, --render-scale, --metalfx, --sharp, --teletubby e --texture-budget 85 richiedono --macos-perf.'
fi
if [ "$WAVE13" -eq 1 ] && [ "$WAVE14" -eq 1 ]; then
    fail 'Scegli un solo profilo tra --wave13 e --wave14.'
fi
if [ "$PIPELINE_BOOK" -eq 1 ] && [ "$WARM_USED" -eq 1 ]; then
    fail 'Scegli --pipeline-book per la raccolta o --warm-used per preparare la cache.'
fi
if [ "$WAVE14" -eq 0 ] && { [ "$PIPELINE_BOOK" -eq 1 ] || [ "$WARM_USED" -eq 1 ]; }; then
    fail 'Le opzioni --pipeline-book e --warm-used richiedono --wave14.'
fi
select_runtime_profile "$MACOS_PERF" "$WAVE13" "$WAVE14"
case "$CONSOLE" in series-s|series-x) ;; *) fail 'La console deve essere series-s o series-x.' ;; esac
case "$RESOLUTION" in 1920x1080|2560x1440|3840x2160) ;; *) fail 'La risoluzione deve essere 1920x1080, 2560x1440 o 3840x2160.' ;; esac
if [ "$MACOS_PERF" -eq 1 ]; then
    case "$BUDGET" in 85|70|55) ;; *) fail 'Il budget texture deve essere 85, 70 o 55.' ;; esac
else
    case "$BUDGET" in 70|55) ;; *) fail 'Il budget texture deve essere 70 o 55.' ;; esac
fi
case "$RENDER_SCALE" in
    0.35) RENDER_PCT=35 ;;
    0.4|0.40) RENDER_SCALE=0.4; RENDER_PCT=40 ;;
    0.5|0.50) RENDER_SCALE=0.5; RENDER_PCT=50 ;;
    0.67) RENDER_PCT=67 ;;
    *) fail 'La scala render deve essere 0.35, 0.4, 0.5 o 0.67.' ;;
esac
case "$METALFX" in 0|1) ;; *) fail 'Il valore di --metalfx deve essere 0 o 1.' ;; esac
case "$TELETUBBY" in
    off|purple|green|yellow|red|duo) ;;
    *) fail 'Il valore di --teletubby deve essere purple, green, yellow, red, duo o off.' ;;
esac
SHARP_VALID=$(LC_ALL=C /usr/bin/awk -v s="$SHARP" 'BEGIN {
    if (s ~ /^([0-9]+(\.[0-9]+)?|\.[0-9]+)$/ && s + 0 >= 0 && s + 0 <= 1) print "1"; else print "0";
}')
[ "$SHARP_VALID" = "1" ] || fail 'Il valore di --sharp deve essere un numero tra 0.0 e 1.0.'
SHARP_ON=$(LC_ALL=C /usr/bin/awk -v s="$SHARP" 'BEGIN { print (s + 0 > 0) ? "1" : "0"; }')
[ -f "$STATE/settings" ] || fail 'Prima esegui Setup.command.'
{
    IFS= read -r GAME_DIR &&
    IFS= read -r BOTTLE || fail 'Configurazione incompleta. Riesegui Setup.command.'
    IFS= read -r SAVED_FAST_SERVER || SAVED_FAST_SERVER=
    IFS= read -r SAVED_BACKEND_REQUIREMENT || SAVED_BACKEND_REQUIREMENT=
} < "$STATE/settings"
FAST_SERVER=${FAST_SERVER:-$SAVED_FAST_SERVER}
if [ "$SAVED_BACKEND_REQUIREMENT" = require-gptk4 ]; then REQUIRE_GPTK4=1; fi
validate_inputs
read_runtime
validate_fastwine
select_d3dmetal "$REQUIRE_GPTK4"
D3DM_IS_3=0
case "$D3DM_VER" in 3|3.*) D3DM_IS_3=1 ;; esac
BACKEND_LABEL=${D3DM_VER:-unknown}
if [ -n "$GPTK_OVERLAY_CX_ROOT" ]; then BACKEND_LABEL="$BACKEND_LABEL (overlay)"; fi
if [ "$D3DM_IS_3" -eq 1 ]; then BACKEND_LABEL="$BACKEND_LABEL (compat mode)"; fi
METALFX_ACTIVE=0
if [ "$MACOS_PERF" -eq 1 ] && [ "$METALFX" -eq 1 ]; then
    if [ "$D3DM_IS_4" -eq 1 ] &&
       [ -e "$D3DM_ROOT/lib64/apple_gptk/wine/x86_64-windows/nvngx.dll" ] &&
       [ -e "$D3DM_ROOT/lib64/apple_gptk/wine/x86_64-unix/nvngx.so" ]; then
        METALFX_ACTIVE=1
    else
        printf 'Avviso: MetalFX 4 non disponibile (richiede --macos-perf + D3DMetal 4 + nvngx.dll/nvngx.so): fallback a TAA2U interno.\n' >&2
    fi
fi
OPT_TEX_OVERRIDE=${VICTORY_TEX_OVERRIDE:-}
if [ "$TELETUBBY_CLEARED" -eq 1 ]; then
    OPT_TEX_OVERRIDE=""
fi
TEX_OVERRIDE_WIN=""
SKIN_LABEL=""
if [ "$MACOS_PERF" -eq 1 ]; then
    if [ "$TELETUBBY" != "off" ]; then
        TELETUBBY_DIR="$STATE/skins/teletubby-$TELETUBBY"
        TEX_OVERRIDE_WIN="Z:$TELETUBBY_DIR"
        SKIN_LABEL=" | Teletubby ($TELETUBBY)"
    elif [ -n "$OPT_TEX_OVERRIDE" ] && [ "$OPT_TEX_OVERRIDE" != "0" ]; then
        case "$OPT_TEX_OVERRIDE" in
            *$'\n'*|*$'\r'*) fail 'VICTORY_TEX_OVERRIDE deve stare su una sola riga.' ;;
            [A-Za-z]:*) TEX_OVERRIDE_WIN="$OPT_TEX_OVERRIDE" ;;
            /*)         TEX_OVERRIDE_WIN="Z:$OPT_TEX_OVERRIDE" ;;
            *)          TEX_OVERRIDE_WIN="Z:$(pwd -P)/$OPT_TEX_OVERRIDE" ;;
        esac
        SKIN_LABEL=" | TexOverride"
    fi
fi
if [ "$MACOS_PERF" -eq 1 ]; then
    if [ "$METALFX_ACTIVE" -eq 1 ]; then UPSCALER_LABEL="MetalFX 4"; else UPSCALER_LABEL="TAA2U"; fi
    if [ "$SHARP_ON" -eq 1 ]; then SHARP_LABEL=" | RCAS $SHARP"; else SHARP_LABEL=""; fi
    printf 'Graphics V5 (--macos-perf | %s) | bottle %s | D3DMetal %s | %s | render %s%% | %s%s%s | texture %s%%\n' \
        "$CONSOLE" "$BOTTLE" "$BACKEND_LABEL" "$RESOLUTION" "$RENDER_PCT" "$UPSCALER_LABEL" "$SHARP_LABEL" "$SKIN_LABEL" "$BUDGET"
else
    printf 'Graphics V5 | bottle %s | D3DMetal %s | 1920x1080 | render 50%% | texture %s%%\n' "$BOTTLE" "$BACKEND_LABEL" "$BUDGET"
fi
if [ "$WAVE13" -eq 1 ]; then printf 'Wave 13 correctness candidate (isolated runtime)\n'; fi
if [ "$WAVE14" -eq 1 ]; then
    printf 'Wave 14.1 (runtime isolato)\n'
fi
if [ "$CHECK" -eq 1 ]; then
    if [ -n "$FAST_SERVER" ]; then
        printf 'FastWine: configurato per CrossOver 26.3.\n'
    else
        printf 'FastWine: non configurato.\n'
    fi
    exit 0
fi

umask 077
mkdir -p "$STATE/cache" "$STATE/data" "$STATE/logs"
lock="$STATE/session.lock"
mkdir "$lock" 2>/dev/null || fail "Una sessione è già aperta, oppure è rimasto $lock dopo un arresto forzato."
trap 'rmdir "$lock"' EXIT
if [ "$TELETUBBY" != "off" ]; then
    TELETUBBY_PACK_VER=$(/usr/bin/awk -F= '/^PACK_VERSION[[:space:]]*=/ { gsub(/[[:space:]]/, "", $2); print $2; exit }' "$ROOT/tools/teletubby_skin.py")
    if [ ! -f "$TELETUBBY_DIR/manifest.txt" ] ||
       [ "$ROOT/tools/teletubby_skin.py" -nt "$TELETUBBY_DIR/manifest.txt" ] ||
       [ "$ROOT/tools/ttpf_mips.py" -nt "$TELETUBBY_DIR/manifest.txt" ] ||
       [ -z "$TELETUBBY_PACK_VER" ] ||
       ! /usr/bin/grep -Fqx "# teletubby_skin_version=${TELETUBBY_PACK_VER}" "$TELETUBBY_DIR/manifest.txt"; then
        printf 'Generazione skin Teletubby (%s) in %s...\n' "$TELETUBBY" "$TELETUBBY_DIR"
        /usr/bin/python3 -I "$ROOT/tools/teletubby_skin.py" \
            --game-dir "$GAME_DIR" --out-dir "$TELETUBBY_DIR" --color "$TELETUBBY" ||
            fail "Generazione skin Teletubby ($TELETUBBY) fallita."
    fi
fi
log=$(mktemp "$STATE/logs/graphics-v5-$(date +%Y%m%d-%H%M%S).XXXXXXXX")
printf 'Log: %s\n' "$log"

# Ignore inherited profile overrides so the published settings are reproducible
# Preserve explicit performance options and the Wave 14 switches for their corresponding profiles.
OPT_FPS_LIMIT=${VICTORY_FPS_LIMIT:-}
OPT_FAST_FENCE=${VICTORY_3R1_FAST_FENCE:-0}
OPT_ALIAS_TEXTURES=${VICTORY_3R1_ALIAS_TEXTURES:-0}
OPT_ADAPTIVE_TEXTURE=${VICTORY_3R1_ADAPTIVE_TEXTURE:-0}
OPT_SKIP_EXHAUSTED=${VICTORY_3R1_TEXTURE_SKIP_EXHAUSTED:-0}
for key in ${!VICTORY_@}; do unset "$key"; done
unset D3DM_ENABLE_METALFX
export CX_ROOT CX_BOTTLE_PATH="$BOTTLES" WINEPREFIX="$BOTTLES/$BOTTLE"
export ROSETTA_ADVERTISE_AVX=1 RUST_MIN_STACK=8388608 WINEDEBUG=-all
if [ "$METALFX_ACTIVE" -eq 1 ]; then
    export WINEDLLOVERRIDES='mscoree,mshtml=;winedbg.exe=d;d3d12,d3d12core,dxgi,nvngx=b;dxcompiler,dxil=n,b'
else
    export WINEDLLOVERRIDES='mscoree,mshtml=;winedbg.exe=d;d3d12,d3d12core,dxgi=b;dxcompiler,dxil=n,b'
fi
export VICTORY_GAME_DIR="Z:$GAME_DIR" VICTORY_CACHE_DIR="Z:$STATE/cache" VICTORY_DATA_DIR="Z:$STATE/data"
export VICTORY_CONSOLE="$CONSOLE" VICTORY_RESOLUTION="$RESOLUTION" VICTORY_DISPLAY_MODE="$RESOLUTION"
export VICTORY_RENDER_SCALE="$RENDER_SCALE" VICTORY_TEXTURE_ROOM_PERCENT="$BUDGET"
if [ "$METALFX_ACTIVE" -eq 1 ]; then
    export VICTORY_OWN_UPSCALER=0 VICTORY_FFX_METALFX=1
else
    export VICTORY_OWN_UPSCALER=1
fi
export VICTORY_ALIAS=1 VICTORY_ALIAS_POOL=1 VICTORY_ALIAS_TILES=1 VICTORY_WAVE_PAIRS=1
export VICTORY_PER_VERTEX_SOLVED=0 VICTORY_LAND_ECHO=0
if [ "$D3DM_IS_3" -eq 1 ]; then
    # Bundled D3DMetal 3.0 hangs the host GPU fence on primitive-varying / center-linked mesh shaders.
    export D3DM_MTL4=0 VICTORY_MAC_PRIMITIVE_VARYINGS=0 VICTORY_PER_VERTEX_CENTER=0
else
    export D3DM_MTL4=1 VICTORY_MAC_PRIMITIVE_VARYINGS=1
fi
export VICTORY_AMBIENT=1 VICTORY_AUDIO_DOWNMIX=1 VICTORY_INDIRECT_BATCH=1 VICTORY_MAP_THREADS=8
export VICTORY_PIPELINE_BOOK="$PIPELINE_BOOK" VICTORY_LOG=info
if [ "$WAVE14" -eq 1 ]; then
    export VICTORY_3R1_FAST_FENCE="$OPT_FAST_FENCE" VICTORY_3R1_ALIAS_TEXTURES="$OPT_ALIAS_TEXTURES"
    export VICTORY_3R1_ADAPTIVE_TEXTURE="$OPT_ADAPTIVE_TEXTURE" VICTORY_3R1_TEXTURE_SKIP_EXHAUSTED="$OPT_SKIP_EXHAUSTED"
fi
if [ "$MACOS_PERF" -eq 1 ]; then
    export VICTORY_WAIT_RESIDENT=0 VICTORY_TEXTURE_NO_WAIT=1 VICTORY_WIDE_SPIN=150
    export VICTORY_INDIRECT_BATCH=2 VICTORY_LIST_FAST=1 VICTORY_PIPELINE_EVERY_DRAW=0
    export VICTORY_THIN=1 VICTORY_THIN_MAC=1 VICTORY_THIN_THREADS=10
    export VICTORY_LATE_WAIT_LISTS=1024 VICTORY_HEAP_SYNC_EARLY=0 VICTORY_EARLY_TEXTURES_MS=6
    export VICTORY_ALIAS_HOLES=1 VICTORY_RELAY=1 VICTORY_RDNA_FLOAT=15
    if [ "$SHARP_ON" -eq 1 ]; then
        export VICTORY_PRESENT_SHARP="$SHARP"
    fi
    if [ -n "$TEX_OVERRIDE_WIN" ]; then
        export VICTORY_TEX_OVERRIDE="$TEX_OVERRIDE_WIN"
    fi
    if [ -n "$OPT_FPS_LIMIT" ]; then
        case "$OPT_FPS_LIMIT" in
            *[!0-9]*) fail 'VICTORY_FPS_LIMIT deve essere un numero intero (0 = sbloccato).' ;;
        esac
        export VICTORY_FPS_LIMIT="$OPT_FPS_LIMIT"
    fi
else
    export VICTORY_JOIN_COPIES=1
fi

# The detected backend and the flags selected for it, in the session log. Version 3 selects the compatibility
# profile; any other version, including an unknown one, keeps the default profile. Whether the D3DM_MTL4 setting
# appears in this D3DMetal at all is a string check on its binary, not proof that Metal 4 is active.
if [ -n "$GPTK_OVERLAY_CX_ROOT" ]; then D3DM_SOURCE=overlay; else D3DM_SOURCE=bundled; fi
D3DM_BIN="$D3DM_ROOT/lib64/apple_gptk/external/D3DMetal.framework/D3DMetal"
if [ ! -f "$D3DM_BIN" ]; then
    D3DM_MTL4_SEEN=unknown
elif LC_ALL=C grep -q -a 'D3DM_MTL4' "$D3DM_BIN"; then
    D3DM_MTL4_SEEN=yes
else
    D3DM_MTL4_SEEN=no
fi
{
    if [ "$WAVE14" -eq 1 ]; then
        printf 'launch: Wave 14.1 catalog=%s warm-used=%s fast-fence=%s alias-textures=%s adaptive-texture=%s skip-exhausted=%s\n' \
            "$PIPELINE_BOOK" "$WARM_USED" "$OPT_FAST_FENCE" "$OPT_ALIAS_TEXTURES" "$OPT_ADAPTIVE_TEXTURE" "$OPT_SKIP_EXHAUSTED"
    fi
    printf 'launch: D3DMetal %s, source %s, compatibility profile %s\n' "${D3DM_VER:-unknown}" "$D3DM_SOURCE" \
        "$([ "$D3DM_IS_3" -eq 1 ] && echo on || echo off)"
    printf 'launch: D3DM_MTL4=%s VICTORY_MAC_PRIMITIVE_VARYINGS=%s VICTORY_PER_VERTEX_CENTER=%s (D3DM_MTL4 setting in this D3DMetal: %s)\n' \
        "$D3DM_MTL4" "$VICTORY_MAC_PRIMITIVE_VARYINGS" "${VICTORY_PER_VERTEX_CENTER:-unset}" "$D3DM_MTL4_SEEN"
} >> "$log"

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
    # Start the server directly in this prefix before CrossOver can start its bundled server.
    # WINESERVER keeps Wine on the same executable if the server times out before a client connects.
    export WINESERVER="$FAST_SERVER"
    fastwine_status=0
    "$WINESERVER" -p10 >> "$log" 2>&1 || fastwine_status=$?
    if [ "$fastwine_status" -eq 2 ]; then
        fail "La bottle '$BOTTLE' ha già un wineserver attivo. Chiudi i programmi della bottle e riprova. Log: $log"
    fi
    if [ "$fastwine_status" -ne 0 ]; then
        if /usr/bin/grep -Fq 'failed to load l_intl.nls' "$log"; then
            fail "FastWine non trova i dati NLS. Verifica ../share/wine/nls/l_intl.nls rispetto al suo binario. Log: $log"
        fi
        fail "Avvio FastWine fallito nella bottle '$BOTTLE'. Log: $log"
    fi
    printf 'FastWine avviato nella bottle %s.\n' "$BOTTLE"
fi

cd "$BIN"
if [ -n "$GPTK_OVERLAY_CX_ROOT" ]; then
    export CX_ENV="CX_ROOT=\"$GPTK_OVERLAY_CX_ROOT\" CX_APPLEGPTK_LIBD3DSHARED_PATH=\"$GPTK_OVERLAY_CX_ROOT/lib64/apple_gptk/external/libd3dshared.dylib\""
else
    unset CX_ENV
fi
if [ "$WARM_USED" -eq 1 ]; then
    runtime_args=(warm --used --jobs 3)
else
    runtime_args=(run "Z:$GAME_DIR/game_scarlett_master.exe" --console "$CONSOLE" --execute)
fi
/usr/bin/caffeinate -dim "$WINE" --bottle "$BOTTLE" --no-update --cx-app \
    "Z:$BIN/victory.exe" "${runtime_args[@]}" >> "$log" 2>&1
if [ "$WARM_USED" -eq 1 ]; then
    /usr/bin/grep -E 'pipelines known|host pipelines produced' "$log" || true
fi
