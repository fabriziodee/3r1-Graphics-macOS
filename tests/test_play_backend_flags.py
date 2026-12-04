#!/usr/bin/env python3
"""Game-free test: Play.command selects its flags from the effective D3DMetal and records them in the session log.

    python -I tests/test_play_backend_flags.py

Three mocked launches with a fake CrossOver whose `wine` only writes down the environment it was given:
  - bundled D3DMetal 3.0, no overlay      -> compatibility profile on  (D3DM_MTL4=0, primitive varyings off);
  - overlay D3DMetal 4.0b3 over a bundled 3.0 -> the overlay's version decides: profile off (D3DM_MTL4=1);
  - bundled framework with no readable version -> "unknown", the default profile is kept.
No game files, no real Wine or GPU; needs bash, shasum, caffeinate and PlistBuddy (macOS).
"""

import hashlib
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLAY_COMMAND = REPO_ROOT / "Play.command"
WANTED = ("D3DM_MTL4", "VICTORY_MAC_PRIMITIVE_VARYINGS", "VICTORY_PER_VERTEX_CENTER", "CX_ENV")
MAC_TOOLS = all(Path(p).is_file() for p in ("/usr/bin/caffeinate", "/usr/bin/shasum", "/usr/libexec/PlistBuddy"))


def _find_bash() -> str | None:
    """Resolve Git for Windows' bash on Windows (not WSL's System32 stub), PATH's elsewhere."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    if git:
        folder = os.path.dirname(os.path.realpath(git))
        for _ in range(3):
            folder = os.path.dirname(folder)
            for candidate in (
                os.path.join(folder, "bin", "bash.exe"),
                os.path.join(folder, "usr", "bin", "bash.exe"),
            ):
                if os.path.isfile(candidate):
                    return candidate
    return None


def write_plist(path: Path, version: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<plist version="1.0"><dict>\n'
        f"  <key>CFBundleShortVersionString</key><string>{version}</string>\n"
        "</dict></plist>\n",
        encoding="utf-8",
    )


class Mock:
    """A fake installation, bottle, game directory and CrossOver under one temporary directory."""

    def __init__(self, root: Path, bundled_version):
        self.root = root
        self.state = root / "Application Support" / "3r1" / "Graphics V5"
        bin_dir = self.state / "bin"
        bottles = root / "Bottles"
        (bottles / "GraphicsV5" / "drive_c").mkdir(parents=True)
        game = root / "Game"
        game.mkdir()
        (game / "game_scarlett_master.exe").write_bytes(b"stub")
        bin_dir.mkdir(parents=True)
        sums = []
        for name in ("victory.exe", "dxcompiler.dll", "dxil.dll"):
            data = f"stub-{name}\n".encode()
            (bin_dir / name).write_bytes(data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        (bin_dir / "runtime.sha256").write_text("".join(sums), encoding="utf-8")
        (self.state / "settings").write_text(f"{game}\nGraphicsV5\n\n", encoding="utf-8")

        cx_app = root / "CrossOver.app"
        self.cx_root = cx_app / "Contents" / "SharedSupport" / "CrossOver"
        self.dump = root / "wine_env.txt"
        wine = self.cx_root / "bin" / "wine"
        wine.parent.mkdir(parents=True)
        lines = "".join(f'printf "{k}=%s\\n" "${{{k}-unset}}" >> "{self.dump}"\n' for k in WANTED)
        wine.write_text("#!/bin/sh\n" + lines + "exit 0\n", encoding="utf-8")
        wine.chmod(wine.stat().st_mode | stat.S_IXUSR)
        framework = self.cx_root / "lib64" / "apple_gptk" / "external" / "D3DMetal.framework"
        framework.mkdir(parents=True)
        if bundled_version is not None:
            write_plist(framework / "Resources" / "Info.plist", bundled_version)

        self.env = dict(os.environ, GRAPHICS_V5_HOME=str(self.state), GRAPHICS_V5_BOTTLES=str(bottles),
                        GRAPHICS_V5_CROSSOVER_APP=str(cx_app))
        for k in ("GRAPHICS_V5_GPTK_CX_ROOT", "GRAPHICS_V5_USE_STOCK_D3DM", "GRAPHICS_V5_FAST_SERVER"):
            self.env.pop(k, None)

    def overlay(self, version: str) -> Path:
        """An overlay CX_ROOT whose apple_gptk holds a D3DMetal of `version`."""
        ov = self.root / "overlay"
        external = ov / "lib64" / "apple_gptk" / "external"
        external.mkdir(parents=True)
        (external / "libd3dshared.dylib").write_bytes(b"stub")
        write_plist(external / "D3DMetal.framework" / "Resources" / "Info.plist", version)
        return ov

    def launch(self, **extra):
        env = dict(self.env, **extra)
        res = subprocess.run(["bash", str(PLAY_COMMAND)], env=env, capture_output=True, text=True, check=False)
        flags = dict(line.split("=", 1) for line in self.dump.read_text(encoding="utf-8").splitlines() if "=" in line)
        logs = sorted((self.state / "logs").glob("graphics-v5-*"))
        log = logs[-1].read_text(encoding="utf-8") if logs else ""
        return res, flags, log


@unittest.skipUnless(MAC_TOOLS, "macOS tools (caffeinate, shasum, PlistBuddy) are needed for a mocked launch")
class BackendFlags(unittest.TestCase):
    def run_case(self, bundled, overlay=None):
        tmp = tempfile.TemporaryDirectory(prefix="backend flags ")
        self.addCleanup(tmp.cleanup)
        mock = Mock(Path(tmp.name), bundled)
        extra = {"GRAPHICS_V5_GPTK_CX_ROOT": str(mock.overlay(overlay))} if overlay else {}
        res, flags, log = mock.launch(**extra)
        self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
        return res.stdout, flags, log

    def test_bundled_3x_selects_the_compatibility_profile(self):
        out, flags, log = self.run_case("3.0")
        self.assertIn("D3DMetal 3.0 (compat mode)", out)
        self.assertEqual((flags["D3DM_MTL4"], flags["VICTORY_MAC_PRIMITIVE_VARYINGS"], flags["VICTORY_PER_VERTEX_CENTER"]),
                         ("0", "0", "0"))
        self.assertEqual(flags["CX_ENV"], "unset")
        self.assertIn("launch: D3DMetal 3.0, source bundled, compatibility profile on", log)
        self.assertIn("launch: D3DM_MTL4=0 VICTORY_MAC_PRIMITIVE_VARYINGS=0 VICTORY_PER_VERTEX_CENTER=0", log)

    def test_overlay_4x_decides_over_a_bundled_3x(self):
        out, flags, log = self.run_case("3.0", overlay="4.0b3")
        self.assertIn("D3DMetal 4.0b3 (overlay)", out)
        self.assertNotIn("compat mode", out)
        self.assertEqual((flags["D3DM_MTL4"], flags["VICTORY_MAC_PRIMITIVE_VARYINGS"], flags["VICTORY_PER_VERTEX_CENTER"]),
                         ("1", "1", "unset"))
        self.assertIn("CX_ROOT=", flags["CX_ENV"])
        self.assertIn("launch: D3DMetal 4.0b3, source overlay, compatibility profile off", log)
        self.assertIn("launch: D3DM_MTL4=1 VICTORY_MAC_PRIMITIVE_VARYINGS=1 VICTORY_PER_VERTEX_CENTER=unset", log)

    def test_unknown_version_keeps_the_default_profile(self):
        out, flags, log = self.run_case(None)
        self.assertIn("D3DMetal unknown", out)
        self.assertEqual((flags["D3DM_MTL4"], flags["VICTORY_MAC_PRIMITIVE_VARYINGS"]), ("1", "1"))
        self.assertIn("launch: D3DMetal unknown, source bundled, compatibility profile off", log)

    def test_the_log_names_no_paths(self):
        _, _, log = self.run_case("3.0", overlay="4.0b3")
        launch = [line for line in log.splitlines() if line.startswith("launch:")]
        self.assertEqual(len(launch), 2)
        self.assertFalse(any("/" in line for line in launch), launch)


class Syntax(unittest.TestCase):
    def test_bash_syntax(self):
        bash = _find_bash()
        if not bash:
            self.skipTest("bash not available")
        res = subprocess.run(
            [bash, "-n", "Play.command"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
