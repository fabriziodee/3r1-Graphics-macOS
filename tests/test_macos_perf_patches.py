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


class TestMacosPerfPatches(unittest.TestCase):
    def test_bash_syntax(self) -> None:
        bash = _find_bash()
        if not bash:
            self.skipTest("bash not available")
        for script in (SETUP_COMMAND, PLAY_COMMAND):
            rel = script.relative_to(REPO_ROOT).as_posix()
            res = subprocess.run([bash, "-n", rel], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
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
        self.assertIn("+++ b/crates/victory-gpu/src/descriptor/host.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/safecopy.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/frame.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/machalias.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/ambient.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/gpu_profile.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/pipeline/make.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/pipeline/library.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/texback.rs", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/ffx/metalfx.rs", perf_text)
        self.assertIn("+++ b/crates/victory-game/src/output.rs", perf_text)
        self.assertIn("+++ b/apps/victory/src/run.rs", perf_text)
        self.assertIn("VICTORY_PIPELINE_WORLD_WORKERS", perf_text)
        self.assertIn("VICTORY_INDIRECT_CARD_BUDGET", perf_text)
        self.assertIn("VICTORY_FFX_METALFX", perf_text)
        self.assertIn("VICTORY_PRESENT_SHARP", perf_text)
        self.assertIn("present_fit_rect", perf_text)
        self.assertIn("present_swap_size", perf_text)
        self.assertIn("present_scale_and_composite_letterbox_and_pillarbox_gpu", perf_text)
        self.assertIn("force_ffx_upscaler", perf_text)
        self.assertIn("patch_ffx_scale_code", perf_text)
        self.assertIn("ReadbackBuffer", perf_text)
        self.assertIn("+++ b/crates/victory-gpu/src/capture.rs", perf_text)
        self.assertIn("VICTORY_MIP_BIAS_MIN", perf_text)
        self.assertIn("patch_mip_lod_bias_code", perf_text)
        self.assertIn("DynamicSlots", perf_text)
        self.assertIn("sync_chunk", perf_text)
        self.assertIn("SameAsMain", perf_text)
        self.assertIn("commit_null", perf_text)
        self.assertIn("release_dynamic_batch", perf_text)
        self.assertIn("+++ b/crates/victory-shader/src/emit/lower.rs", perf_text)
        self.assertIn("+++ b/crates/victory-shader/src/emit/intersect.rs", perf_text)
        self.assertIn("+++ b/crates/victory-shader/src/emit/bitcode/opt.rs", perf_text)
        self.assertIn("+++ b/crates/victory-shader/src/emit/mesh_varyings.rs", perf_text)
        # Must not touch shader_cache.rs, revert base patch's ordinary mesh recovery,
        # include benchmark-only gameinput, or include removed dead-RT skip hacks.
        self.assertNotIn("+++ b/crates/victory-gpu/src/shader_cache.rs", perf_text)
        self.assertNotIn("3r1 GRAPHICS V1: ordinary mesh recovered", perf_text)
        self.assertNotIn("crates/victory-hle/src/modules/gameinput.rs", perf_text)
        self.assertNotIn("VICTORY_SKIP_DEAD_RT", perf_text)
        self.assertNotIn("VICTORY_SKIP_HASHES", perf_text)

    @unittest.skipUnless(
        Path("/usr/bin/caffeinate").is_file() and Path("/usr/bin/shasum").is_file(),
        "macOS /usr/bin/caffeinate and /usr/bin/shasum required",
    )
    def test_play_command_opt_in_perf_flags_preserve_default_profile(self) -> None:
        with tempfile.TemporaryDirectory(prefix="macos perf test ") as tmp:
            root = Path(tmp)
            state = root / "GraphicsV5"
            perf_state = root / "GraphicsV5-macos-perf"
            bottles = root / "Bottles"
            bottle = "GraphicsV5"
            (bottles / bottle / "drive_c").mkdir(parents=True)
            game_dir = root / "Game"
            game_dir.mkdir(parents=True)
            (game_dir / "game_scarlett_master.exe").write_bytes(b"stub")

            for profile_state in (state, perf_state):
                bin_dir = profile_state / "bin"
                bin_dir.mkdir(parents=True)
                checksums = []
                for name in ("victory.exe", "dxcompiler.dll", "dxil.dll"):
                    payload = f"stub-{name}\n".encode()
                    (bin_dir / name).write_bytes(payload)
                    digest = hashlib.sha256(payload).hexdigest()
                    checksums.append(f"{digest}  {name}\n")
                (bin_dir / "runtime.sha256").write_text("".join(checksums), encoding="utf-8")
                (profile_state / "settings").write_text(f"{game_dir}\n{bottle}\n\n", encoding="utf-8")

            # Old installations cannot be selected as the Wave 12 runtime.
            perf_bin = perf_state / "bin-wave12"
            (perf_state / "bin").rename(perf_bin)
            wave12_hash = hashlib.sha256(PERF_PATCH.read_bytes()).hexdigest()
            wave12_manifest = f"patch: {wave12_hash} docs/graphics-v5-macos-perf.patch\n"
            manifest_path = perf_bin / "build-manifest.txt"
            manifest_path.write_text(wave12_manifest, encoding="utf-8")

            cx_app = root / "CrossOver.app"
            wine = cx_app / "Contents" / "SharedSupport" / "CrossOver" / "bin" / "wine"
            wine.parent.mkdir(parents=True)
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
            for k in ("VICTORY_FPS_LIMIT", "GRAPHICS_V5_GPTK_CX_ROOT", "GRAPHICS_V5_USE_STOCK_D3DM", "GRAPHICS_V5_FAST_SERVER"):
                env.pop(k, None)

            env["VICTORY_MEMORY_TELEMETRY"] = "1"
            env["VICTORY_BVH_BUILDER"] = "1"
            env["VICTORY_BVH_NO_HIT"] = "0"

            # Default profile: unchanged (even if VICTORY_FPS_LIMIT is set in caller env)
            default_call_env = env.copy()
            default_call_env["VICTORY_FPS_LIMIT"] = "0"
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND)],
                env=default_call_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            default_env = env_dump.read_text(encoding="utf-8")
            self.assertIn("VICTORY_INDIRECT_BATCH=1\n", default_env)
            self.assertNotIn("VICTORY_THIN=1\n", default_env)
            self.assertNotIn("VICTORY_WAIT_RESIDENT=0\n", default_env)
            self.assertNotIn("VICTORY_ALIAS_HOLES=1\n", default_env)
            self.assertNotIn("VICTORY_RELAY=1\n", default_env)
            self.assertNotIn("VICTORY_RDNA_FLOAT=", default_env)
            self.assertNotIn("VICTORY_FPS_LIMIT=", default_env)

            # Opt-in --macos-perf profile (isolated sibling state, title 30 FPS cap honored by default)
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            perf_env = env_dump.read_text(encoding="utf-8")
            self.assertIn(f"VICTORY_CACHE_DIR=Z:{perf_state}/cache\n", perf_env)
            self.assertNotIn("VICTORY_MEMORY_TELEMETRY=", perf_env)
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
                "VICTORY_ALIAS_HOLES=1",
                "VICTORY_RELAY=1",
                "VICTORY_RDNA_FLOAT=15",
            ):
                self.assertIn(f"{expected}\n", perf_env)
            self.assertNotIn("VICTORY_FPS_LIMIT=", perf_env)

            # Opt-in --macos-perf profile with explicit VICTORY_FPS_LIMIT=0 override
            uncap_env = env.copy()
            uncap_env["VICTORY_FPS_LIMIT"] = "0"
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf"],
                env=uncap_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("VICTORY_FPS_LIMIT=0\n", env_dump.read_text(encoding="utf-8"))

            # Baseline rejects Wave 11 opt-in flags without --macos-perf
            for bad_args in (
                ["--console", "series-x", "--check"],
                ["--metalfx", "1", "--check"],
                ["--sharp", "0.2", "--check"],
                ["--texture-budget", "85", "--check"],
                ["--macos-perf", "--sharp", "1.5", "--check"],
                ["--macos-perf", "--sharp", "NaN", "--check"],
            ):
                res = subprocess.run(
                    ["bash", str(PLAY_COMMAND), *bad_args],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(res.returncode, 0, f"expected failure for {bad_args}")

            invalid_cap_env = dict(env, VICTORY_FPS_LIMIT="abc")
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--macos-perf", "--check"], env=invalid_cap_env,
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("VICTORY_FPS_LIMIT", res.stderr)

            # --quality-1440p without GPTK 4 nvngx bridge falls back cleanly to TAA2U, keeps RCAS
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--quality-1440p"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("fallback a TAA2U", res.stderr)
            fallback_env = env_dump.read_text(encoding="utf-8")
            self.assertIn(f"VICTORY_CACHE_DIR=Z:{perf_state}/cache\n", fallback_env)
            self.assertIn("VICTORY_CONSOLE=series-x\n", fallback_env)
            self.assertIn("VICTORY_RESOLUTION=2560x1440\n", fallback_env)
            self.assertIn("VICTORY_RENDER_SCALE=0.5\n", fallback_env)
            self.assertIn("VICTORY_TEXTURE_ROOM_PERCENT=85\n", fallback_env)
            self.assertIn("VICTORY_OWN_UPSCALER=1\n", fallback_env)
            self.assertIn("VICTORY_PRESENT_SHARP=0.2\n", fallback_env)
            self.assertNotIn("VICTORY_FFX_METALFX=", fallback_env)
            self.assertNotIn("nvngx=b", fallback_env)

            # With GPTK 4 overlay + nvngx.dll/nvngx.so bridge: MetalFX 4 activates for presets
            overlay = root / "cxroot-gptk4"
            ext = overlay / "lib64" / "apple_gptk" / "external"
            ext.mkdir(parents=True)
            (ext / "libd3dshared.dylib").write_bytes(b"gptk4")
            plist = ext / "D3DMetal.framework" / "Resources" / "Info.plist"
            plist.parent.mkdir(parents=True)
            plist.write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<plist version="1.0"><dict>\n'
                "  <key>CFBundleShortVersionString</key><string>4.0b3</string>\n"
                "</dict></plist>\n",
                encoding="utf-8",
            )
            win_dir = overlay / "lib64" / "apple_gptk" / "wine" / "x86_64-windows"
            unix_dir = overlay / "lib64" / "apple_gptk" / "wine" / "x86_64-unix"
            win_dir.mkdir(parents=True)
            unix_dir.mkdir(parents=True)
            (win_dir / "nvngx.dll").write_bytes(b"stub")
            (unix_dir / "nvngx.so").write_bytes(b"stub")

            mfx_env = env.copy()
            mfx_env["GRAPHICS_V5_GPTK_CX_ROOT"] = str(overlay)

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--quality-1440p"],
                env=mfx_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("MetalFX 4 | RCAS 0.2", res.stdout)
            q1440 = env_dump.read_text(encoding="utf-8")
            self.assertIn("VICTORY_OWN_UPSCALER=0\n", q1440)
            self.assertIn("VICTORY_FFX_METALFX=1\n", q1440)
            self.assertIn("VICTORY_PRESENT_SHARP=0.2\n", q1440)
            self.assertIn("d3d12,d3d12core,dxgi,nvngx=b", q1440)

            # --quality-4k defaults to render-scale 0.4 and allows --render-scale 0.5 override
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--quality-4k"],
                env=mfx_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            q4k = env_dump.read_text(encoding="utf-8")
            self.assertIn("VICTORY_RESOLUTION=3840x2160\n", q4k)
            self.assertIn("VICTORY_RENDER_SCALE=0.4\n", q4k)
            self.assertIn("VICTORY_FFX_METALFX=1\n", q4k)

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--quality-4k", "--render-scale", "0.5", "--sharp", "0"],
                env=mfx_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            q4k_ov = env_dump.read_text(encoding="utf-8")
            self.assertIn("VICTORY_RENDER_SCALE=0.5\n", q4k_ov)
            self.assertNotIn("VICTORY_PRESENT_SHARP=", q4k_ov)

            # --sharp-30 preset
            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--sharp-30"],
                env=mfx_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            s30 = env_dump.read_text(encoding="utf-8")
            self.assertIn("VICTORY_CONSOLE=series-s\n", s30)
            self.assertIn("VICTORY_RESOLUTION=1920x1080\n", s30)
            self.assertIn("VICTORY_RENDER_SCALE=0.67\n", s30)
            self.assertIn("VICTORY_PRESENT_SHARP=0.35\n", s30)
            self.assertIn("VICTORY_FFX_METALFX=1\n", s30)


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

            res = subprocess.run(
                ["bash", str(PLAY_COMMAND), "--fast-start", "--m1-max", "--metalfx", "0", "--check"],
                env=mfx_env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("1280x720 | render 50% | TAA2U | texture 70% | FastWine", res.stdout)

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
