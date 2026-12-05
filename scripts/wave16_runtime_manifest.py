"""Wave 16.1: read-only file integrity verification."""

import argparse
import hashlib
import hmac
import json
import re
import sys
from pathlib import Path


def sha256_file(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:
        for chunk in iter(
            lambda: handle.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def verify_manifest(manifest):
    if not isinstance(manifest, dict):
        raise ValueError("Invalid manifest")

    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported schema")

    entries = manifest.get("components")

    if not isinstance(entries, list) or not entries:
        raise ValueError("Empty component list")

    validated = []
    seen = set()

    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid component")

        name = entry.get("id")
        expected = entry.get("sha256")
        raw_path = entry.get("path")

        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,64}", name
        ):
            raise ValueError("Invalid component ID")

        if name in seen:
            raise ValueError("Duplicate component ID")

        seen.add(name)

        if not isinstance(expected, str) or not re.fullmatch(
            r"[A-Fa-f0-9]{64}", expected
        ):
            raise ValueError("Invalid expected SHA-256")

        if not isinstance(raw_path, str):
            raise ValueError("Invalid component path")

        path = Path(raw_path)

        if not path.is_absolute():
            raise ValueError("Absolute path required")

        validated.append((name, path, expected.lower()))

    results = []

    for name, path, expected in validated:
        try:
            if not path.is_file():
                status = "missing-or-not-regular"
            else:
                actual = sha256_file(path)

                status = (
                    "match"
                    if hmac.compare_digest(actual, expected)
                    else "hash-mismatch"
                )

        except OSError:
            status = "unreadable"

        results.append({
            "id": name,
            "status": status,
        })

    passed = all(
        item["status"] == "match"
        for item in results
    )

    return {
        "schema_version": 1,
        "wave": "16.1",
        "components": results,
        "integrity_pass": passed,
        "provenance_verified": False,
        "compatibility_verified": False,
        "gameplay_ready": False,
        "runtime_executed": False,
        "runtime_modified": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Read-only integrity verifier"
    )

    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()

    try:
        with args.manifest.open("r", encoding="utf-8") as f:
            manifest = json.load(f)

        result = verify_manifest(manifest)

    except (OSError, ValueError, TypeError):
        print(json.dumps({
            "integrity_pass": False,
            "error": "invalid-or-unreadable-manifest",
        }))
        return 2

    print(json.dumps(result, indent=2))

    return 0 if result["integrity_pass"] else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    raise SystemExit(main())
