#!/usr/bin/env python3
"""Game-free regression tests for non-invasive Apple GPTK CX_ROOT overlay support."""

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
SETUP_OVERLAY = REPO_ROOT / "scripts" / "setup-gptk-overlay.sh"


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


def _write_plist(path: Path, version: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        f"  <key>CFBundleShortVersionString</key><string>{version}</string>\n"
        "</dict></plist>\n",
        encoding="utf-8",
    )


def _setup_mock_env(root: Path):
    parent = root / "Application Support" / "3r1"
    state = parent / "Graphics V5"
    bin_dir = state / "bin"
    bottles = root / "CrossOver Bottles"
    bottle = "GraphicsV5"
    (bottles / bottle / "drive_c").mkdir(parents=True)
    game_dir = root / "Game Dir"
    game_dir.mkdir(parents=True)
    (game_dir / "game_scarlett_master.exe").write_bytes(b"stub")

    bin_dir.mkdir(parents=True)
    checksums = []
    for name in ("victory.exe", "dxcompiler.dll", "dxil.dll"):
        payload = f"stub-{name}\n".encode()
        (bin_dir / name).write_bytes(payload)
        digest = hashlib.sha256(payload).hexdigest()
        checksums.append(f"{digest}  {name}\n")
    (bin_dir / "runtime.sha256").write_text("".join(checksums), encoding="utf-8")
    (state / "settings").write_text(f"{game_dir}\n{bottle}\n\n", encoding="utf-8")

    cx_app = root / "CrossOver App.app"
    cx_root = cx_app / "Contents" / "SharedSupport" / "CrossOver"
    wine = cx_root / "bin" / "wine"
    wine.parent.mkdir(parents=True)
    env_dump = root / "wine_cx_env.txt"
    wine.write_text(
        "#!/bin/sh\n"
        f'printf "%s" "${{CX_ENV:-UNSET}}" > "{env_dump}"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    wine.chmod(wine.stat().st_mode | stat.S_IXUSR)
    (cx_root / "share").mkdir(parents=True)
    (cx_root / "lib64" / "apple_gptk" / "external").mkdir(parents=True)
    (cx_root / "lib64" / "libdummy.dylib").write_bytes(b"orig")
    _write_plist(
        cx_root / "lib64" / "apple_gptk" / "external" / "D3DMetal.framework" / "Resources" / "Info.plist",
        "3.0",
    )

    gptk_lib = root / "GPTK 4.0b3" / "redist" / "lib"
    (gptk_lib / "external").mkdir(parents=True)
    (gptk_lib / "external" / "libd3dshared.dylib").write_bytes(b"gptk4")
    _write_plist(
        gptk_lib / "external" / "D3DMetal.framework" / "Resources" / "Info.plist",
        "4.0b3",
    )

    env = os.environ.copy()
    env["GRAPHICS_V5_HOME"] = str(state)
    env["GRAPHICS_V5_BOTTLES"] = str(bottles)
    env["GRAPHICS_V5_CROSSOVER_APP"] = str(cx_app)
    env.pop("GRAPHICS_V5_GPTK_CX_ROOT", None)
    env.pop("GRAPHICS_V5_USE_STOCK_D3DM", None)
    return parent, state, cx_root, gptk_lib, env_dump, env


class TestGptkOverlay(unittest.TestCase):
    def test_bash_syntax(self) -> None:
        bash = _find_bash()
        if not bash:
            self.skipTest("bash not available")
        for script in (PLAY_COMMAND, SETUP_OVERLAY):
            rel = script.relative_to(REPO_ROOT).as_posix()
            res = subprocess.run([bash, "-n", rel], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"{script}: {res.stderr}")

    @unittest.skipUnless(
        Path("/usr/bin/caffeinate").is_file()
        and Path("/usr/bin/shasum").is_file()
        and Path("/usr/libexec/PlistBuddy").is_file(),
        "macOS tools required for end-to-end overlay test",
    )
    def test_setup_overlay_and_play_command_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory(prefix="gptk overlay test ") as tmp:
            root = Path(tmp)
            parent, state, cx_root, gptk_lib, env_dump, env = _setup_mock_env(root)
            overlay = parent / "cxroot-gptk4"

            # 1. Build overlay from redist root; CrossOver.app stays unmodified
            res = subprocess.run(
                ["bash", str(SETUP_OVERLAY), "--gptk-lib", str(gptk_lib.parent.parent)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("D3DMetal 4.0b3", res.stdout)
            self.assertTrue(overlay.is_dir())
            self.assertTrue((overlay / "lib64" / "apple_gptk").is_symlink())
            self.assertEqual(os.readlink(overlay / "lib64" / "apple_gptk"), str(gptk_lib))
            self.assertEqual(
                (cx_root / "lib64" / "apple_gptk" / "external" / "D3DMetal.framework" / "Resources" / "Info.plist")
                .read_text(encoding="utf-8")
                .count("3.0"),
                1,
            )

            # 2. Auto-detected overlay sets CX_ENV and prints version
            res = subprocess.run(["bash", str(PLAY_COMMAND)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("D3DMetal 4.0b3 (overlay)", res.stdout)
            cx_env = env_dump.read_text(encoding="utf-8")
            self.assertIn(f'CX_ROOT="{overlay}"', cx_env)
            self.assertIn(f'CX_APPLEGPTK_LIBD3DSHARED_PATH="{overlay}/lib64/apple_gptk/external/libd3dshared.dylib"', cx_env)
            self.assertFalse((state / "session.lock").exists())

            # 3. GRAPHICS_V5_USE_STOCK_D3DM=1 bypasses auto-detected overlay and clears inherited CX_ENV
            env_stock = env.copy()
            env_stock["GRAPHICS_V5_USE_STOCK_D3DM"] = "1"
            env_stock["CX_ENV"] = 'CX_ROOT="/stale/overlay"'
            res = subprocess.run(["bash", str(PLAY_COMMAND)], env=env_stock, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertNotIn("(overlay)", res.stdout)
            self.assertEqual(env_dump.read_text(encoding="utf-8"), "UNSET")

            # 4. Explicit relative path fails cleanly
            env_bad = env.copy()
            env_bad["GRAPHICS_V5_GPTK_CX_ROOT"] = "relative/overlay"
            res = subprocess.run(["bash", str(PLAY_COMMAND), "--check"], env=env_bad, capture_output=True, text=True, check=False)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("percorso assoluto", res.stderr)

    @unittest.skipUnless(
        Path("/usr/bin/shasum").is_file() and Path("/usr/libexec/PlistBuddy").is_file(),
        "macOS tools required for launcher preflight",
    )
    def test_required_gptk4_rejects_fallback_and_incomplete_installations(self) -> None:
        with tempfile.TemporaryDirectory(prefix="required gptk test ") as tmp:
            root = Path(tmp)
            parent, state, _, gptk_lib, env_dump, env = _setup_mock_env(root)
            settings = state / "settings"
            saved_settings = settings.read_bytes()
            setup = REPO_ROOT / "Setup.command"
            overlay = parent / "cxroot-gptk4"
            commands = (
                ("bash", str(setup), "--game-dir", str(root / "Game Dir"), "--bottle", "GraphicsV5", "--require-gptk4"),
                ("bash", str(PLAY_COMMAND), "--require-gptk4", "--check"),
            )

            def check(command, expected):
                result = subprocess.run(command, env=env, capture_output=True, text=True, check=False)
                if expected:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected, result.stderr)
                    self.assertEqual(settings.read_bytes(), saved_settings)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(env_dump.exists())

            for command in commands:
                check(command, "rilevato 3.0")
            subprocess.run(
                ["bash", str(SETUP_OVERLAY), "--gptk-lib", str(gptk_lib)],
                env=env, capture_output=True, text=True, check=True,
            )
            for command in commands:
                check(command, "Installazione D3DMetal 4 incompleta")

            framework = gptk_lib / "external" / "D3DMetal.framework"
            (framework / "D3DMetal").write_bytes(b"synthetic framework")
            for command in commands:
                check(command, None)
            self.assertTrue(overlay.is_dir())
            self.assertEqual(settings.read_bytes(), saved_settings + b"require-gptk4\n")
            saved_settings = settings.read_bytes()
            env["GRAPHICS_V5_USE_STOCK_D3DM"] = "1"
            check(("bash", str(PLAY_COMMAND), "--check"), "rilevato 3.0")

    @unittest.skipUnless(
        Path("/usr/bin/shasum").is_file() and Path("/usr/libexec/PlistBuddy").is_file(),
        "macOS tools required for FastWine preflight",
    )
    def test_fastwine_starts_in_selected_prefix_and_stops_on_existing_server(self) -> None:
        with tempfile.TemporaryDirectory(prefix="fastwine prefix test ") as tmp:
            root = Path(tmp)
            _, state, cx_root, _, env_dump, env = _setup_mock_env(root)
            _write_plist(cx_root.parent.parent / "Info.plist", "26.3")
            nls = root / "FastWine" / "share" / "wine" / "nls"
            nls.mkdir(parents=True)
            (nls / "l_intl.nls").touch()
            server = root / "FastWine" / "bin" / "wineserver"
            server.parent.mkdir()
            server.write_text(
                "#!/bin/sh\n"
                'printf "%s\\n" "$WINEPREFIX" "$WINESERVER" "$1"\n'
                "exit 2\n",
                encoding="utf-8",
            )
            server.chmod(0o700)

            result = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--fast-server", str(server)],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ha già un wineserver attivo", result.stderr)
            self.assertFalse(env_dump.exists())
            log = next((state / "logs").glob("graphics-v5-*")).read_text(encoding="utf-8")
            self.assertIn(str(Path(env["GRAPHICS_V5_BOTTLES"]) / "GraphicsV5"), log)
            self.assertIn(str(server), log)
            self.assertIn("-p10", log)

    @unittest.skipUnless(
        Path("/usr/bin/caffeinate").is_file()
        and Path("/usr/bin/shasum").is_file()
        and Path("/usr/libexec/PlistBuddy").is_file(),
        "macOS tools required for end-to-end overlay test",
    )
    def test_setup_overlay_wires_metalfx_nvngx_bridge_without_mutating_source(self) -> None:
        with tempfile.TemporaryDirectory(prefix="gptk metalfx test ") as tmp:
            root = Path(tmp)
            parent, _, cx_root, gptk_lib, _, env = _setup_mock_env(root)
            win_src = gptk_lib / "wine" / "x86_64-windows"
            unix_src = gptk_lib / "wine" / "x86_64-unix"
            win_src.mkdir(parents=True)
            unix_src.mkdir(parents=True)
            (win_src / "nvngx-on-metalfx.dll").write_bytes(b"metalfx-bridge")
            (unix_src / "d3d12.so").write_bytes(b"d3d12-unix")
            overlay = parent / "cxroot-gptk4-mfx"

            res = subprocess.run(
                ["bash", str(SETUP_OVERLAY), "--gptk-lib", str(gptk_lib), "--output", str(overlay)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("MetalFX 4 Wine bridge ready: nvngx.dll -> nvngx-on-metalfx.dll", res.stdout)

            nvngx_dll = overlay / "lib64" / "apple_gptk" / "wine" / "x86_64-windows" / "nvngx.dll"
            nvngx_so = overlay / "lib64" / "apple_gptk" / "wine" / "x86_64-unix" / "nvngx.so"
            self.assertTrue(nvngx_dll.is_symlink())
            self.assertTrue(nvngx_so.is_symlink())
            self.assertEqual(os.readlink(nvngx_dll), "nvngx-on-metalfx.dll")
            self.assertEqual(os.readlink(nvngx_so), "../../external/libd3dshared.dylib")
            self.assertEqual(nvngx_dll.read_bytes(), b"metalfx-bridge")
            self.assertEqual(nvngx_so.read_bytes(), b"gptk4")

            # Source GPTK directory and CrossOver.app remain unmodified
            self.assertFalse((win_src / "nvngx.dll").exists())
            self.assertFalse((unix_src / "nvngx.so").exists())
            self.assertEqual(
                (cx_root / "lib64" / "apple_gptk" / "external" / "D3DMetal.framework" / "Resources" / "Info.plist")
                .read_text(encoding="utf-8")
                .count("3.0"),
                1,
            )


if __name__ == "__main__":
    unittest.main()
