#!/usr/bin/env python3
"""Game-free regression test for Play.command --cx-app argument quoting."""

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


class TestPlayCommandArgs(unittest.TestCase):
    def test_bash_syntax(self) -> None:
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

    def test_all_merged_shell_entrypoints_parse(self) -> None:
        bash = _find_bash()
        if not bash:
            self.skipTest("bash not available")
        for rel in ("Setup.command", "Play.command", "scripts/graphics-v5-common.sh",
                    "scripts/setup-gptk-overlay.sh", "scripts/graphics-v5-repro-check.sh"):
            with self.subTest(path=rel):
                result = subprocess.run([bash, "-n", rel], cwd=REPO_ROOT,
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_runtime_profiles_are_isolated_and_patch_order_is_preserved(self) -> None:
        bash = _find_bash()
        if not bash:
            self.skipTest("bash not available")
        env = dict(
            os.environ,
            GRAPHICS_V5_HOME="/tmp/Graphics V5",
            MSYS_NO_PATHCONV="1",
            MSYS2_ENV_CONV_EXCL="GRAPHICS_V5_HOME",
        )
        for mode, fifo in (("0", "0"), ("1", "0"), ("1", "1")):
            with self.subTest(mode=mode, fifo=fifo):
                result = subprocess.run(
                    [bash, "-c", 'source "$1"; select_runtime_profile "$2" "$3"; printf "%s\\n" "$STATE" "$BIN" "$PATCHES"',
                     "_", "scripts/graphics-v5-common.sh", mode, fifo],
                    cwd=REPO_ROOT, env=env, capture_output=True, text=True, check=True)
                state, binary, patches = result.stdout.splitlines()
                expected = "/tmp/Graphics V5" + ("-macos-perf" if mode == "1" else "")
                self.assertEqual(state, expected)
                self.assertEqual(binary, expected + ("/bin-wave12" if mode == "1" else "/bin"))
                expected_patches = ["docs/graphics-v5-v4-base.patch", "docs/graphics-v5-xor-water-recovery.patch"]
                if mode == "1":
                    expected_patches += [
                        "docs/graphics-v5-rosetta-wide-stores.patch",
                        "docs/graphics-v5-macos-perf.patch",
                        "docs/graphics-johnny-memory-telemetry.patch",
                        "docs/graphics-wave12-disabled-bvh-pipelines.patch",
                    ]
                    if fifo == "0":
                        expected_patches.append("docs/graphics-wave12-retirement.patch")
                self.assertEqual(patches.split(), expected_patches)

    def test_cx_app_uses_quoted_z_drive_path(self) -> None:
        text = PLAY_COMMAND.read_text(encoding="utf-8")
        self.assertIn('"Z:$BIN/victory.exe"', text)
        self.assertIn('"Z:$GAME_DIR/game_scarlett_master.exe"', text)

    @unittest.skipUnless(
        Path("/usr/bin/caffeinate").is_file() and Path("/usr/bin/shasum").is_file(),
        "macOS /usr/bin/caffeinate and /usr/bin/shasum required for end-to-end launcher run",
    )
    def test_mocked_wine_receives_quoted_z_paths_with_spaces(self) -> None:
        with tempfile.TemporaryDirectory(prefix="play cmd test ") as tmp:
            root = Path(tmp)
            state = root / "Application Support" / "3r1" / "Graphics V5"
            bin_dir = state / "bin"
            bottles = root / "CrossOver Bottles"
            bottle = "GraphicsV5"
            (bottles / bottle / "drive_c").mkdir(parents=True)
            game_dir = root / "Game Dir With Spaces"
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
            wine = cx_app / "Contents" / "SharedSupport" / "CrossOver" / "bin" / "wine"
            wine.parent.mkdir(parents=True)
            argv_dump = root / "wine_argv.txt"
            wine.write_text(
                "#!/bin/sh\n"
                f'printf "%s\\n" "$@" > "{argv_dump}"\n'
                "exit 0\n",
                encoding="utf-8",
            )
            wine.chmod(wine.stat().st_mode | stat.S_IXUSR)

            env = os.environ.copy()
            env["GRAPHICS_V5_HOME"] = str(state)
            env["GRAPHICS_V5_BOTTLES"] = str(bottles)
            env["GRAPHICS_V5_CROSSOVER_APP"] = str(cx_app)
            for k in ("GRAPHICS_V5_GPTK_CX_ROOT", "GRAPHICS_V5_USE_STOCK_D3DM", "GRAPHICS_V5_FAST_SERVER"):
                env.pop(k, None)

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertTrue(argv_dump.is_file(), "mock wine launcher was not invoked")

            argv = argv_dump.read_text(encoding="utf-8").splitlines()
            expected_bin = f"Z:{bin_dir}/victory.exe"
            expected_game = f"Z:{game_dir}/game_scarlett_master.exe"
            self.assertEqual(
                argv,
                [
                    "--bottle",
                    bottle,
                    "--no-update",
                    "--cx-app",
                    expected_bin,
                    "run",
                    expected_game,
                    "--console",
                    "series-s",
                    "--execute",
                ],
            )
            self.assertFalse((state / "session.lock").exists())

            # Opt-in --quality-1440p passes --console series-x against isolated -macos-perf state
            perf_state = root / "Application Support" / "3r1" / "Graphics V5-macos-perf"
            perf_bin = perf_state / "bin-wave12"
            perf_bin.mkdir(parents=True)
            perf_sums = []
            for name in ("victory.exe", "dxcompiler.dll", "dxil.dll"):
                payload = f"stub-{name}\n".encode()
                (perf_bin / name).write_bytes(payload)
                digest = hashlib.sha256(payload).hexdigest()
                perf_sums.append(f"{digest}  {name}\n")
            (perf_bin / "runtime.sha256").write_text("".join(perf_sums), encoding="utf-8")
            patch = "docs/graphics-v5-macos-perf.patch"
            wave12_hash = hashlib.sha256((REPO_ROOT / patch).read_bytes()).hexdigest()
            (perf_bin / "build-manifest.txt").write_text(
                f"patch: {wave12_hash} {patch}\n", encoding="utf-8",
            )
            (perf_state / "settings").write_text(f"{game_dir}\n{bottle}\n\n", encoding="utf-8")

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--quality-1440p"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            argv_perf = argv_dump.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                argv_perf,
                [
                    "--bottle",
                    bottle,
                    "--no-update",
                    "--cx-app",
                    f"Z:{perf_bin}/victory.exe",
                    "run",
                    expected_game,
                    "--console",
                    "series-x",
                    "--execute",
                ],
            )
            self.assertFalse((perf_state / "session.lock").exists())


if __name__ == "__main__":
    unittest.main()
