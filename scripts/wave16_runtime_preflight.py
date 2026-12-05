"""Wave 16.0: independent read-only provider inventory."""

import argparse
import json
import os
import platform
import plistlib
import shutil
import sys
from pathlib import Path


def executable(path):
    return path.is_file() and os.access(path, os.X_OK)


def plist_version(path):
    try:
        with path.open("rb") as f:
            data = plistlib.load(f)

        if not isinstance(data, dict):
            return "unknown"

        return str(
            data.get("CFBundleShortVersionString")
            or data.get("CFBundleVersion")
            or "unknown"
        )
    except (OSError, ValueError, TypeError,
            plistlib.InvalidFileException):
        return "unknown"


def inspect_crossover(app):
    app = Path(app)
    root = app / "Contents/SharedSupport/CrossOver"

    return {
        "provider": "crossover",
        "available": executable(root / "bin/wine"),
        "version": plist_version(
            app / "Contents/Info.plist"
        ),
    }


def inspect_d3dmetal(root):
    external = Path(root) / "lib64/apple_gptk/external"
    framework = external / "D3DMetal.framework"

    return {
        "provider": "d3dmetal",
        "available": all(p.is_file() for p in (
            framework / "D3DMetal",
            framework / "Resources/Info.plist",
            external / "libd3dshared.dylib",
        )),
        "version": plist_version(
            framework / "Resources/Info.plist"
        ),
    }


def discover(home, wine_path=None, apps=None, overlay=None):
    home = Path(home)

    if apps is None:
        apps = [
            Path("/Applications/CrossOver.app"),
            home / "Applications/CrossOver.app",
        ]

    providers = [{
        "provider": "wine",
        "available": bool(
            wine_path and executable(Path(wine_path))
        ),
        "version": "not-probed",
    }]

    for app in apps:
        app = Path(app)
        providers.append(inspect_crossover(app))
        providers.append(inspect_d3dmetal(
            app / "Contents/SharedSupport/CrossOver"
        ))

    if overlay:
        candidate = inspect_d3dmetal(overlay)
        candidate["source"] = "explicit-overlay"
        providers.append(candidate)

    return {
        "schema_version": 1,
        "wave": "16.0",
        "host": {
            "system": platform.system(),
            "architecture": platform.machine(),
            "macos_version": platform.mac_ver()[0],
        },
        "providers": providers,
        "compatibility_loader": "not-verified",
        "provenance_verified": False,
        "gameplay_ready": False,
        "runtime_executed": False,
        "runtime_modified": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Read-only provider inventory"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    apps = [
        Path("/Applications/CrossOver.app"),
        Path.home() / "Applications/CrossOver.app",
    ]

    explicit = os.environ.get(
        "GRAPHICS_V5_CROSSOVER_APP"
    )

    if explicit:
        apps.insert(0, Path(explicit))

    result = discover(
        Path.home(),
        wine_path=shutil.which("wine"),
        apps=list(dict.fromkeys(apps)),
        overlay=os.environ.get(
            "GRAPHICS_V5_GPTK_CX_ROOT"
        ),
    )

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for provider in result["providers"]:
            print(
                provider["provider"].upper(),
                "DETECTED" if provider["available"]
                else "NOT DETECTED",
                provider["version"],
            )

        print("COMPATIBILITY LOADER: NOT VERIFIED")
        print("PROVENANCE: NOT VERIFIED")
        print("GAMEPLAY READY: NO")
        print("RUNTIME EXECUTED: NO")

    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    raise SystemExit(main())
