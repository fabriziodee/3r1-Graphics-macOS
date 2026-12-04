# Work directory of scripts/graphics-v5-repro-check.sh (Bash 3.2 and later; macOS and Linux). Sourced after
# graphics-v5-common.sh, which provides fail(). Kept apart so tests/test_repro_workdir.py checks it without a toolchain.
#
# The work dir is the only place the check writes and the only place it deletes from. These functions refuse a path
# that is not already canonical (no symlink anywhere in it, no "..", no trailing "/"), a system or account root, a
# path that overlaps this repository, the Graphics V5 state, Cargo or rustup, any VIctory source tree, a directory
# that someone else owns or others can write, and a non-empty directory that is not marked as this script's. Only
# the subdirectories the script itself created (recorded beside the marker) are ever deleted.

REPRO_MARKER=.graphics-v5-repro
REPRO_MARKER_TEXT='graphics-v5-repro-check work dir 1'
REPRO_LOCK=.lock

# _owner_and_mode PATH: "<uid> <mode string>" of PATH itself (not what a symlink points to).
_owner_and_mode() {
    ls -ldn -- "$1" | awk '{print $3, $1}'
}

# _check_ours PATH WHAT: PATH is a real directory or file owned by this user and not writable by group or others.
_check_ours() {
    local path=$1 what=$2 uid mode
    [ ! -L "$path" ] || fail "$what is a symbolic link: $path"
    set -- $(_owner_and_mode "$path")
    uid=$1 mode=$2
    [ "$uid" = "$(id -u)" ] || fail "$what is not owned by you: $path"
    case "$mode" in
        ?????w????*|????????w?*) fail "$what is writable by group or others: $path" ;;
    esac
}

# _inside A B: A is B or below it.
_inside() {
    case "$1/" in "$2"/*) return 0 ;; esac
    return 1
}

# _canonical_existing DIR: the physical path of an existing directory.
_canonical_existing() {
    (cd -P -- "$1" 2>/dev/null && pwd -P)
}

# check_work_dir_path WORK: refuses unsafe paths; does not create anything.
check_work_dir_path() {
    local work=$1 parent leaf canon guard dir depth
    case "$work" in /*) ;; *) fail '--work-dir must be an absolute path.' ;; esac
    case "$work" in *$'\n'*|*$'\r'*|*' '*|*$'\t'*) fail '--work-dir must be one line without spaces.' ;; esac
    case "$work" in */|*//*|*/./*|*/../*|*/.|*/..) fail "--work-dir must be written in canonical form: $work" ;; esac
    [ ! -L "$work" ] || fail "--work-dir is a symbolic link: $work"
    parent=$(dirname -- "$work")
    leaf=$(basename -- "$work")
    canon=$(_canonical_existing "$parent") || fail "The parent of --work-dir must exist: $parent"
    canon="${canon%/}/$leaf"
    [ "$canon" = "$work" ] ||
        fail "--work-dir must be its canonical path (a symbolic link is in it): use $canon"
    depth=$(printf '%s' "$work" | tr -cd '/' | wc -c | tr -d ' ')
    [ "$depth" -ge 3 ] || fail "--work-dir is too close to the root; use a directory at least three levels deep: $work"
    for guard in /System /usr /bin /sbin /etc /dev /proc /Library /Applications /opt /private/etc /private/var/db; do
        ! _inside "$work" "$guard" || fail "--work-dir is inside a system directory: $work"
    done
    for guard in "$HOME" "$ROOT" "$STATE" "${CARGO_HOME:-$HOME/.cargo}" "${RUSTUP_HOME:-$HOME/.rustup}"; do
        [ -n "$guard" ] || continue
        dir=$(_canonical_existing "$guard") || dir=$guard
        [ "$work" != "$dir" ] || fail "--work-dir is $guard itself."
        ! _inside "$work" "$dir" || [ "$dir" = "$(_canonical_existing "$HOME" || printf '%s' "$HOME")" ] ||
            fail "--work-dir is inside $guard: $work"
        ! _inside "$dir" "$work" || fail "--work-dir contains $guard: $work"
    done
    dir=$work
    while [ "$dir" != / ]; do
        [ ! -e "$dir/.victory-root" ] || fail "--work-dir is inside a VIctory source tree ($dir): $work"
        dir=$(dirname -- "$dir")
    done
}

# prepare_work_dir WORK: checks the path, creates the directory if missing (mode 700) or adopts an empty one of
# yours, and checks or writes the marker. A non-empty directory without this script's marker is refused.
prepare_work_dir() {
    local work=$1 marker
    check_work_dir_path "$work"
    if [ ! -e "$work" ]; then
        (umask 077 && mkdir -- "$work") || fail "Cannot create $work."
    fi
    [ -d "$work" ] || fail "--work-dir is not a directory: $work"
    _check_ours "$work" 'The work dir'
    marker="$work/$REPRO_MARKER"
    if [ -e "$marker" ] || [ -L "$marker" ]; then
        _check_ours "$marker" 'The work dir marker'
        [ -f "$marker" ] || fail "The work dir marker is not a file: $marker"
        [ "$(cat -- "$marker")" = "$REPRO_MARKER_TEXT" ] || fail "The work dir marker is not this script's: $marker"
    elif [ -n "$(ls -A -- "$work")" ]; then
        fail "$work is not empty and was not made by this script."
    else
        (umask 077 && printf '%s\n' "$REPRO_MARKER_TEXT" > "$marker")
    fi
}

# lock_work_dir WORK: one run at a time. The caller releases it with unlock_work_dir (an EXIT trap).
lock_work_dir() {
    mkdir -- "$1/$REPRO_LOCK" 2>/dev/null ||
        fail "Another run holds $1/$REPRO_LOCK. If no run is active, remove that empty directory and try again."
    REPRO_LOCKED=$1/$REPRO_LOCK
}

unlock_work_dir() {
    if [ -n "${REPRO_LOCKED:-}" ]; then
        rmdir -- "$REPRO_LOCKED" 2>/dev/null || true
        REPRO_LOCKED=
    fi
}

# check_owned_subdir WORK NAME: a subdirectory this script may delete: missing, or recorded as created by it
# (WORK/.owned-NAME) and a real directory of yours. Anything else is refused and left alone.
check_owned_subdir() {
    local work=$1 name=$2 dir token
    dir="$work/$name"
    token="$work/.owned-$name"
    if [ -e "$dir" ] || [ -L "$dir" ]; then
        [ -f "$token" ] && [ ! -L "$token" ] ||
            fail "$dir exists but this script did not create it; it is left as it is. Move it away or use another --work-dir."
        _check_ours "$token" 'The ownership record'
        [ -d "$dir" ] || fail "$dir is not a directory."
        _check_ours "$dir" "$name"
    fi
}

# reset_owned_subdir WORK NAME: deletes WORK/NAME if the script created it, then creates it again, empty, and
# records it as the script's.
reset_owned_subdir() {
    local work=$1 name=$2
    check_owned_subdir "$work" "$name"
    if [ -e "$work/$name" ]; then
        rm -rf -- "${work:?}/${name:?}"
    fi
    (umask 077 && mkdir -- "$work/$name")
    (umask 077 && : > "$work/.owned-$name")
}
