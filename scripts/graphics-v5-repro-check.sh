#!/bin/bash
# Opt-in reproducibility check of the Graphics V5 runtime build (macOS Bash 3.2). Not part of Setup or Play.
#
# Builds the pinned VIctory revision with the same patches N times from clean, always in the same directory, with
# a deterministic PE timestamp and the Cargo and Rust toolchain paths remapped. Keeps every unstripped executable,
# compares stripped copies separately, and writes a sanitized manifest and a report. It never touches the installed
# runtime, its runtime.sha256, the launch settings, Cargo's or Git's global configuration, or any game file.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
source "$ROOT/scripts/graphics-v5-common.sh"
source "$ROOT/scripts/graphics-v5-workdir.sh"

usage() {
    cat <<'USAGE'
Usage: bash scripts/graphics-v5-repro-check.sh --work-dir /absolute/dir [--runs 2] [--source-repo URL|DIR] [--offline]
       bash scripts/graphics-v5-repro-check.sh --work-dir /absolute/dir --validate-only
--work-dir must be written as its canonical path (no symbolic link in it), owned by you and not writable by others.
It is created if missing; an existing one must be empty or a previous work dir of this script. --validate-only checks
the work dir and its lock and exits without building. For a check across user accounts, run it in each account with
the same --work-dir path and compare the "stripped:" lines of the manifests.
USAGE
}

WORK=
RUNS=2
SOURCE_REPO=$UPSTREAM
OFFLINE=()
VALIDATE_ONLY=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --work-dir|--runs|--source-repo)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail "Missing value for $1."
            case "$1" in
                --work-dir) WORK=$2 ;;
                --runs) RUNS=$2 ;;
                --source-repo) SOURCE_REPO=$2 ;;
            esac
            shift 2 ;;
        --offline) OFFLINE=(--offline); shift ;;
        --validate-only) VALIDATE_ONLY=1; shift ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Unknown option: $1. Use --help." ;;
    esac
done
[ -n "$WORK" ] || { usage >&2; fail '--work-dir is required.'; }
case "$RUNS" in [2-9]) ;; *) fail '--runs must be 2 to 9.' ;; esac
prepare_work_dir "$WORK"
lock_work_dir "$WORK"
trap unlock_work_dir EXIT
src="$WORK/src"
out="$WORK/out"
# Refuse before building anything if a directory the script would delete is not its own.
check_owned_subdir "$WORK" src
check_owned_subdir "$WORK" out
if [ "$VALIDATE_ONLY" -eq 1 ]; then
    printf 'Work dir OK: %s\n' "$WORK"
    exit 0
fi

export PATH="/opt/homebrew/bin:$PATH"
command -v rustup >/dev/null || fail 'Install Rust with rustup.'
command -v x86_64-w64-mingw32-gcc >/dev/null || fail 'Install mingw-w64 with Homebrew.'
command -v x86_64-w64-mingw32-objcopy >/dev/null || fail 'mingw-w64 objcopy is missing.'
if [ "${OFFLINE[0]:-}" = --offline ]; then
    [ -d "$SOURCE_REPO" ] || fail 'Use --source-repo with a local checkout for --offline.'
    rustup target list --installed --toolchain 1.98.1 | grep -qx x86_64-pc-windows-gnu ||
        fail 'Install the x86_64-pc-windows-gnu target for Rust 1.98.1 first.'
else
    rustup toolchain install 1.98.1 --profile minimal --target x86_64-pc-windows-gnu
fi
export CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=$(command -v x86_64-w64-mingw32-gcc)
# Homebrew's rustup is keg-only and installs no `rustc` proxy on PATH; name the pinned compiler directly.
RUSTC=$(rustup which --toolchain 1.98.1 rustc)
export RUSTC

# Per-invocation only: nothing is written to ~/.cargo/config.toml or to the environment of other programs.
cargo_home=$(cd "${CARGO_HOME:-$HOME/.cargo}" && pwd -P)
sysroot=$(rustup run 1.98.1 rustc --print sysroot)
FLAGS="-C link-arg=-Wl,--no-insert-timestamp --remap-path-prefix=$cargo_home=/cargo --remap-path-prefix=$sysroot=/rustc"
# The recorded flags name the remapped roots by role, not by this account's paths.
FLAGS_RECORD='-C link-arg=-Wl,--no-insert-timestamp --remap-path-prefix=<CARGO_HOME>=/cargo --remap-path-prefix=<rustc sysroot>=/rustc'

# env!("CARGO_MANIFEST_DIR") is compiled into the runtime (its source-tree guard, victory-core/src/policy.rs) and
# --remap-path-prefix does not change it, so every run builds in the same directory: $WORK/src.
# Only these flags apply: flags inherited from the environment would make the builds differ.
unset CARGO_ENCODED_RUSTFLAGS CARGO_BUILD_RUSTFLAGS
reset_owned_subdir "$WORK" out
i=1
while [ "$i" -le "$RUNS" ]; do
    printf 'Clean build %s of %s in %s\n' "$i" "$RUNS" "$src"
    reset_owned_subdir "$WORK" src
    git -C "$src" init --quiet
    git -C "$src" fetch --quiet --depth=1 -- "$SOURCE_REPO" "$PIN"
    git -C "$src" checkout --quiet --detach "$PIN"
    for patch in $PATCHES; do git -C "$src" apply --check "$ROOT/$patch"; git -C "$src" apply "$ROOT/$patch"; done
    (
        cd "$src"
        RUSTFLAGS="$FLAGS" rustup run 1.98.1 cargo build --release --locked "${OFFLINE[@]:+${OFFLINE[@]}}" \
            --target-dir "$src/target" --target x86_64-pc-windows-gnu -p victory
    ) > "$out/build-$i.log" 2>&1 || fail "Build $i failed; see $out/build-$i.log."
    mkdir "$out/run-$i"
    cp "$src/target/x86_64-pc-windows-gnu/release/victory.exe" "$out/run-$i/victory.exe"
    # objcopy stamps the PE header with the current time unless SOURCE_DATE_EPOCH is set (for this command only).
    SOURCE_DATE_EPOCH=0 x86_64-w64-mingw32-objcopy --strip-all "$out/run-$i/victory.exe" "$out/run-$i/victory.stripped.exe"
    i=$((i + 1))
done

manifest="$WORK/build-manifest.txt"
write_build_manifest "$manifest" "$ROOT" "$out/run-1/victory.exe" "repro-check profile: $FLAGS_RECORD"
same_full=1
same_stripped=1
same_sections=1
i=1
while [ "$i" -le "$RUNS" ]; do
    full=$(/usr/bin/shasum -a 256 "$out/run-$i/victory.exe" | cut -d' ' -f1)
    stripped=$(/usr/bin/shasum -a 256 "$out/run-$i/victory.stripped.exe" | cut -d' ' -f1)
    printf 'run %s unstripped: %s\nrun %s stripped: %s\n' "$i" "$full" "$i" "$stripped" >> "$manifest"
    if [ "$i" -gt 1 ]; then
        [ "$full" = "$first_full" ] || same_full=0
        [ "$stripped" = "$first_stripped" ] || same_stripped=0
        python3 -I "$ROOT/tools/pe_section_hashes.py" "$out/run-1/victory.exe" "$out/run-$i/victory.exe" \
            > "$out/sections-1-$i.txt" || same_sections=0
    else
        first_full=$full
        first_stripped=$stripped
    fi
    i=$((i + 1))
done
printf 'stripped: %s\n' "$first_stripped" >> "$manifest"
printf 'note: compare across accounts only between builds made with the same --work-dir path (not recorded here)\n' >> "$manifest"

report() { printf '%s\n' "$*" | tee -a "$WORK/report.txt"; }
: > "$WORK/report.txt"
report "Runs: $RUNS clean builds in the same directory."
report "Unstripped executables identical: $([ "$same_full" -eq 1 ] && echo yes || echo no)"
report "Normalized section hashes identical: $([ "$same_sections" -eq 1 ] && echo yes || echo no) (see out/sections-*.txt)"
report "Stripped copies identical: $([ "$same_stripped" -eq 1 ] && echo yes || echo no)"
report "Manifest: $manifest"
report "The installed runtime and its runtime.sha256 were not touched."
[ "$same_stripped" -eq 1 ]
