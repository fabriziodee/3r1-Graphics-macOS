#!/bin/bash
set -euo pipefail

# Build a non-invasive symlink CX_ROOT overlay that swaps CrossOver's bundled
# lib64/apple_gptk with a user-supplied Apple Game Porting Toolkit directory
# without modifying CrossOver.app (preserving its macOS code signature).

ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
source "$ROOT/scripts/graphics-v5-common.sh"

usage() {
    cat <<'USAGE'
Usage: bash scripts/setup-gptk-overlay.sh --gptk-lib "/path/to/gptk/redist/lib" [--output "/path/to/cxroot-gptk4"]

Creates a symlink CX_ROOT overlay pointing lib64/apple_gptk to the supplied
Apple Game Porting Toolkit library directory (containing external/D3DMetal.framework
and external/libd3dshared.dylib) while leaving CrossOver.app unmodified.
When nvngx-on-metalfx.dll is present, also wires the nvngx.dll / nvngx.so
Wine bridge symlinks for native Apple MetalFX 4 Temporal upscaling.
USAGE
}

GPTK_LIB=
OUTPUT="$(dirname "$STATE")/cxroot-gptk4"
while [ "$#" -gt 0 ]; do
    case "$1" in
        --gptk-lib)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail "Valore mancante per $1."
            GPTK_LIB=$2; shift 2 ;;
        --output)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail "Valore mancante per $1."
            OUTPUT=$2; shift 2 ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Opzione sconosciuta: $1. Usa --help." ;;
    esac
done

[ -n "$GPTK_LIB" ] || fail 'Indica --gptk-lib "/percorso/gptk/redist/lib".'
case "$GPTK_LIB:$OUTPUT" in
    *$'\n'*|*$'\r'*) fail 'I percorsi devono stare su una sola riga.' ;;
esac
case "$GPTK_LIB" in /*) ;; *) fail '--gptk-lib deve essere un percorso assoluto.' ;; esac
case "$OUTPUT" in /*) ;; *) fail '--output deve essere un percorso assoluto.' ;; esac

# Accept either <dir>/external/... or <dir>/redist/lib/external/...
GPTK_LIB=${GPTK_LIB%/}
if [ ! -f "$GPTK_LIB/external/libd3dshared.dylib" ] && [ -f "$GPTK_LIB/redist/lib/external/libd3dshared.dylib" ]; then
    GPTK_LIB="$GPTK_LIB/redist/lib"
fi
[ -f "$GPTK_LIB/external/libd3dshared.dylib" ] ||
    fail "libd3dshared.dylib assente in $GPTK_LIB/external."
[ -f "$GPTK_LIB/external/D3DMetal.framework/Resources/Info.plist" ] ||
    fail "D3DMetal.framework assente in $GPTK_LIB/external."
[ -d "$CX_ROOT/lib64" ] || fail "CrossOver CX_ROOT non trovato in $CX_ROOT."

# Refuse existing destinations (including symlinks) rather than modifying them.
[ ! -e "$OUTPUT" ] && [ ! -L "$OUTPUT" ] || fail "Destinazione già esistente: $OUTPUT. Scegli un nuovo percorso."
parent=$(dirname "$OUTPUT")
[ -d "$parent" ] || fail "Crea prima la cartella padre: $parent."
parent=$(cd "$parent" && pwd -P)
cx_app_real=$(cd "$CX_APP" && pwd -P)
case "$parent/" in "$cx_app_real/"*) fail "La destinazione non può trovarsi dentro CrossOver.app." ;; esac
OUTPUT="$parent/$(basename "$OUTPUT")"
mkdir "$OUTPUT" || fail "Impossibile creare una nuova destinazione: $OUTPUT."
mkdir "$OUTPUT/lib64"
# Symlink top-level entries from CX_ROOT except lib64
for entry in "$CX_ROOT"/*; do
    base=$(basename "$entry")
    [ "$base" = "lib64" ] && continue
    ln -sfn "$entry" "$OUTPUT/$base"
done
# Symlink lib64 entries from CX_ROOT/lib64 except apple_gptk
for entry in "$CX_ROOT/lib64"/*; do
    base=$(basename "$entry")
    [ "$base" = "apple_gptk" ] && continue
    ln -sfn "$entry" "$OUTPUT/lib64/$base"
done
if [ -f "$GPTK_LIB/wine/x86_64-windows/nvngx-on-metalfx.dll" ]; then
    # Materialize apple_gptk/wine/{x86_64-windows,x86_64-unix} in the overlay so
    # we can expose nvngx.dll / nvngx.so without mutating the source GPTK_LIB.
    mkdir -p "$OUTPUT/lib64/apple_gptk/wine/x86_64-windows" "$OUTPUT/lib64/apple_gptk/wine/x86_64-unix"
    for entry in "$GPTK_LIB"/*; do
        [ -e "$entry" ] || [ -L "$entry" ] || continue
        base=$(basename "$entry")
        [ "$base" = "wine" ] && continue
        ln -sfn "$entry" "$OUTPUT/lib64/apple_gptk/$base"
    done
    for entry in "$GPTK_LIB/wine"/*; do
        [ -e "$entry" ] || [ -L "$entry" ] || continue
        base=$(basename "$entry")
        [ "$base" = "x86_64-windows" ] || [ "$base" = "x86_64-unix" ] && continue
        ln -sfn "$entry" "$OUTPUT/lib64/apple_gptk/wine/$base"
    done
    for entry in "$GPTK_LIB/wine/x86_64-windows"/*; do
        [ -e "$entry" ] || [ -L "$entry" ] || continue
        base=$(basename "$entry")
        ln -sfn "$entry" "$OUTPUT/lib64/apple_gptk/wine/x86_64-windows/$base"
    done
    if [ -d "$GPTK_LIB/wine/x86_64-unix" ]; then
        for entry in "$GPTK_LIB/wine/x86_64-unix"/*; do
            [ -e "$entry" ] || [ -L "$entry" ] || continue
            base=$(basename "$entry")
            ln -sfn "$entry" "$OUTPUT/lib64/apple_gptk/wine/x86_64-unix/$base"
        done
    fi
    ln -sfn nvngx-on-metalfx.dll "$OUTPUT/lib64/apple_gptk/wine/x86_64-windows/nvngx.dll"
    ln -sfn ../../external/libd3dshared.dylib "$OUTPUT/lib64/apple_gptk/wine/x86_64-unix/nvngx.so"
else
    ln -sfn "$GPTK_LIB" "$OUTPUT/lib64/apple_gptk"
fi

D3DM_VER=$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' \
    "$OUTPUT/lib64/apple_gptk/external/D3DMetal.framework/Resources/Info.plist" 2>/dev/null || printf 'unknown')
printf 'GPTK overlay ready: %s (D3DMetal %s)\n' "$OUTPUT" "$D3DM_VER"
if [ -e "$OUTPUT/lib64/apple_gptk/wine/x86_64-windows/nvngx.dll" ] &&
   [ -e "$OUTPUT/lib64/apple_gptk/wine/x86_64-unix/nvngx.so" ]; then
    printf 'MetalFX 4 Wine bridge ready: nvngx.dll -> nvngx-on-metalfx.dll\n'
fi
printf 'CrossOver.app left unmodified: %s\n' "$CX_APP"
