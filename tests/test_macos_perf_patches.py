#!/usr/bin/env python3
"""Game-free regression tests for opt-in macOS Rosetta wide-stores & perf patches."""

import hashlib
import os
import plistlib
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SETUP_COMMAND = REPO_ROOT / "Setup.command"
PLAY_COMMAND = REPO_ROOT / "Play.command"
WIDE_PATCH = REPO_ROOT / "docs" / "graphics-v5-rosetta-wide-stores.patch"
PERF_PATCH = REPO_ROOT / "docs" / "graphics-v5-macos-perf.patch"


class TestMacosPerfPatches(unittest.TestCase):
    def test_bash_syntax(self) -> None:
        for script in (SETUP_COMMAND, PLAY_COMMAND):
            res = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"{script}: {res.stderr}")

    def test_patch_files_are_present_and_well_formed(self) -> None:
        for patch in (WIDE_PATCH, PERF_PATCH):
            self.assertTrue(patch.is_file(), f"missing patch {patch}")
            text = patch.read_text(encoding="utf-8")
            self.assertIn("diff --git ", text)
            self.assertIn("+++ b/", text)
            self.assertNotIn("/Users/", text)

        wide_text = WIDE_PATCH.read_text(encoding="utf-8")
        self.assertIn("+++ b/crates/victory-loader/src/wide.rs", wide_text)
        self.assertIn("+++ b/xtask/src/wide_stores.rs", wide_text)

        perf_text = PERF_PATCH.read_text(encoding="utf-8")
        self.assertIn("+++ b/crates/victory-gpu/src/read_mostly.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/list_copies.rs", perf_text)
        self.assertIn("global texture MIP LOD bias clamped", perf_text)
        self.assertIn("fn sync_chunk", perf_text)
        self.assertIn("fn pack_rgb_rows", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/descriptor/host.rs", perf_text)
        # Must not revert base patch's ordinary mesh recovery or touch benchmark-only gameinput
        self.assertNotIn("3r1 GRAPHICS V1: ordinary mesh recovered", perf_text)
        self.assertNotIn("crates/victory-hle/src/modules/gameinput.rs", perf_text)

    @unittest.skipUnless(
        Path("/usr/bin/caffeinate").is_file() and Path("/usr/bin/shasum").is_file(),
        "macOS /usr/bin/caffeinate and /usr/bin/shasum required",
    )
    def test_play_command_opt_in_perf_flags_preserve_default_profile(self) -> None:
        with tempfile.TemporaryDirectory(prefix="macos perf test ") as tmp:
            root = Path(tmp)
            state = root / "GraphicsV5"
            bin_dir = state / "bin"
            bottles = root / "Bottles"
            bottle = "GraphicsV5"
            (bottles / bottle / "drive_c").mkdir(parents=True)
            game_dir = root / "Game"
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

            cx_app = root / "CrossOver.app"
            wine = cx_app / "Contents" / "SharedSupport" / "CrossOver" / "bin" / "wine"
            wine.parent.mkdir(parents=True)
            # --macos-perf resolves settings and binaries in its own state directory.
            perf_state = state.with_name(state.name + "-macos-perf")
            shutil.copytree(state, perf_state)
            # Old installations cannot be selected as the Wave 12 runtime.
            perf_bin = perf_state / "bin-wave12"
            (perf_state / "bin").rename(perf_bin)
            wave12_hash = hashlib.sha256(PERF_PATCH.read_bytes()).hexdigest()
            wave12_manifest = f"patch: {wave12_hash} docs/graphics-v5-macos-perf.patch\n"
            manifest_path = perf_bin / "build-manifest.txt"
            manifest_path.write_text(wave12_manifest, encoding="utf-8")

            env_dump = root / "wine_env.txt"
            wine.write_text(
                "#!/bin/sh\n"
                f'env | sort > "{env_dump}"\n'
                "exit 0\n",
                encoding="utf-8",
            )
            wine.chmod(wine.stat().st_mode | stat.S_IXUSR)

            env = os.environ.copy()
            env["GRAPHICS_V5_HOME"] = str(state)
            env["GRAPHICS_V5_BOTTLES"] = str(bottles)
            env["GRAPHICS_V5_CROSSOVER_APP"] = str(cx_app)
            env["VICTORY_MEMORY_TELEMETRY"] = "1"  # inherited values are ignored
            env["VICTORY_FPS_LIMIT"] = "0"
            env["VICTORY_BVH_BUILDER"] = "1"
            env["VICTORY_BVH_NO_HIT"] = "0"

            # Default profile: unchanged
            res = subprocess.run(["bash", str(PLAY_COMMAND)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            default_env = env_dump.read_text(encoding="utf-8")
            self.assertIn("VICTORY_INDIRECT_BATCH=1\n", default_env)
            self.assertNotIn("VICTORY_THIN=1\n", default_env)
            self.assertNotIn("VICTORY_WAIT_RESIDENT=0\n", default_env)
            self.assertNotIn("VICTORY_FPS_LIMIT=", default_env)

            # Opt-in --macos-perf profile
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            perf_env = env_dump.read_text(encoding="utf-8")
            self.assertNotIn("VICTORY_MEMORY_TELEMETRY=", perf_env)
            self.assertIn("VICTORY_FPS_LIMIT=0\n", perf_env)
            for expected in (
                "VICTORY_WAIT_RESIDENT=0",
                "VICTORY_TEXTURE_NO_WAIT=1",
                "VICTORY_WIDE_SPIN=150",
                "VICTORY_INDIRECT_BATCH=2",
                "VICTORY_LIST_FAST=1",
                "VICTORY_PIPELINE_EVERY_DRAW=0",
                "VICTORY_THIN=1",
                "VICTORY_THIN_MAC=1",
                "VICTORY_THIN_THREADS=10",
                "VICTORY_LATE_WAIT_LISTS=1024",
                "VICTORY_HEAP_SYNC_EARLY=0",
                "VICTORY_EARLY_TEXTURES_MS=6",
                "CX_GRAPHICS_BACKEND=d3dmetal",
                "VICTORY_BVH_BUILDER=0",
                "VICTORY_BVH_NO_HIT=1",
            ):
                self.assertIn(f"{expected}\n", perf_env)

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf", "--memory-telemetry"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("non include la telemetria", res.stderr)

            manifest_path.write_text(
                wave12_manifest + f"patch: {'a' * 64} docs/graphics-johnny-memory-telemetry.patch\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf", "--memory-telemetry"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("VICTORY_MEMORY_TELEMETRY=1\n", env_dump.read_text(encoding="utf-8"))

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--m1-max", "--check"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("Wave 12", res.stdout)
            self.assertIn("1280x720 | render 50%", res.stdout)

            fast_server = perf_state / "fastwine-26.3" / "bin" / "wineserver"
            fast_server.parent.mkdir(parents=True)
            fast_server.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            fast_server.chmod(fast_server.stat().st_mode | stat.S_IXUSR)
            with (cx_app / "Contents" / "Info.plist").open("wb") as stream:
                plistlib.dump({"CFBundleShortVersionString": "26.3"}, stream)
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--fast-start", "--sharp-30", "--check"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("FastWine", res.stdout)
            self.assertIn("1920x1080 | render 67%", res.stdout)

            wrong_manifest = wave12_manifest.replace(wave12_hash, "a" * 64)
            full_manifest = manifest_path.read_text(encoding="utf-8")
            manifest_path.write_text(wrong_manifest, encoding="utf-8")
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf", "--check"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("non corrisponde alla Wave 12", res.stderr)
            manifest_path.write_text(full_manifest, encoding="utf-8")

            # A matching hash inside legacy bin is insufficient for --macos-perf.
            perf_bin.rename(perf_state / "bin")
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf", "--check"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Installazione mancante", res.stderr)
            (perf_state / "bin").rename(perf_bin)

            setup = ["bash", str(SETUP_COMMAND), "--macos-perf", "--game-dir", str(game_dir)]
            res = subprocess.run(
                setup, env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Il runtime esistente è la baseline FIFO", res.stderr)
            res = subprocess.run(
                [*setup, "--retirement-baseline"], env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
