#!/usr/bin/env python3
"""Local-only runtime checkpoint: preserve small runtime/launcher files and verify bytes.

Example (only after operator confirms visible world rendering):
  python3 scripts/runtime_checkpoint.py capture /local/checkpoint \
      --stage world-visible /local/runtime.exe /local/launcher.sh
  python3 scripts/runtime_checkpoint.py verify /local/checkpoint

Include the delegated launcher and runtime configuration files explicitly.
Do not supply game data, keys, dumps, caches or directories. Checkpoints
contain local paths and file bytes: keep them outside Git and cloud storage.
This tool neither launches nor restores a runtime automatically.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

LIMIT = 256 * 1024 * 1024

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def local_checkpoint(path):
    path = path.expanduser().resolve()
    if any(p in {"Mobile Documents", "CloudStorage", ".git"} for p in path.parts):
        raise ValueError("Choose a local checkpoint outside cloud storage and Git.")
    if any((p / ".git").exists() for p in (path, *path.parents)):
        raise ValueError("Checkpoint must be outside a Git worktree.")
    return path

def capture(target, stage, sources):
    target = local_checkpoint(target)
    if target.exists():
        raise ValueError("Checkpoint exists; choose a new directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    paths = [p.expanduser().resolve(strict=True) for p in sources]
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate source file.")
    if any(not p.is_file() for p in paths):
        raise ValueError("Only regular files are supported.")
    if sum(p.stat().st_size for p in paths) > LIMIT:
        raise ValueError("Checkpoint exceeds 256 MiB; do not copy game data or caches.")
    temp = Path(tempfile.mkdtemp(prefix=".runtime-checkpoint-", dir=target.parent))
    try:
        entries = []
        for i, path in enumerate(paths):
            before = digest(path)
            name = f"{i:03d}-{path.name}"
            dest = temp / name
            shutil.copy2(path, dest)
            if digest(dest) != before or digest(path) != before:
                raise ValueError(f"Source changed while copying: {path}")
            entries.append({"source": str(path), "file": name,
                            "sha256": before, "bytes": dest.stat().st_size})
        manifest = {"schema": 1, "operator_reported_stage": stage, "files": entries}
        (temp / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
        # Atomic publication on the same filesystem. Refuse a racing destination.
        if target.exists():
            raise ValueError("Checkpoint destination appeared during capture.")
        os.rename(temp, target)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    print(f"Checkpoint preserved: {target} (stage is operator-reported, not a test result)")

def verify(target):
    target = local_checkpoint(target)
    data = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not data.get("files"):
        raise ValueError("Invalid checkpoint manifest.")
    ok = True
    for entry in data["files"]:
        name = entry["file"]
        if Path(name).name != name:
            raise ValueError("Invalid checkpoint filename.")
        saved = target / name
        source = Path(entry["source"])
        archive_ok = saved.is_file() and digest(saved) == entry["sha256"]
        active_ok = source.is_file() and digest(source) == entry["sha256"]
        print(f"{name}: saved={'PASS' if archive_ok else 'FAIL'} active={'PASS' if active_ok else 'CHANGED/MISSING'}")
        ok = ok and archive_ok and active_ok
    print("Stage (operator report):", data["operator_reported_stage"])
    return 0 if ok else 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("capture")
    c.add_argument("target", type=Path)
    c.add_argument("--stage", required=True, choices=["menu", "loading", "world-visible", "gameplay"])
    c.add_argument("sources", type=Path, nargs="+")
    v = sub.add_parser("verify")
    v.add_argument("target", type=Path)
    a = parser.parse_args()
    try:
        if a.command == "capture":
            capture(a.target, a.stage, a.sources)
            return 0
        return verify(a.target)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    try:  # a redirected stdout is strict ANSI code page under -I; write '?' for what it cannot encode
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    sys.exit(main())
