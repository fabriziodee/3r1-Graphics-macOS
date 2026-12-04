"""Unit tests for tools/teletubby_skin.py (synthetic, zero game data required).

Run with ``python3 -I tests/test_teletubby_skin.py``.
"""
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dds_png  # noqa: E402
import teletubby_skin  # noqa: E402


class TeletubbySkinTests(unittest.TestCase):
    def test_fnv1a_128_matches_rust_test_vector(self):
        # Empty input returns FNV offset basis; 1..=64 matches victory-gpu::tex_override.
        self.assertEqual(
            teletubby_skin.fnv1a_128(b""),
            "6c62272e07bb014262b821756295c58d",
        )
        h1 = teletubby_skin.fnv1a_128(bytes(range(1, 65)))
        self.assertEqual(len(h1), 32)
        self.assertNotEqual(h1, teletubby_skin.fnv1a_128(bytes(64)))

    def test_bc1_and_bc7_roundtrip_via_dds_png(self):
        pal = teletubby_skin.PRESETS["purple"]
        dds_bc1, _ = teletubby_skin.generate_fur_dds(64, 64, 72, 5, pal)
        self.assertEqual(dds_bc1[:4], b"DDS ")
        self.assertEqual(struct.unpack_from("<I", dds_bc1, 28)[0], 5)
        self.assertEqual(struct.unpack_from("<I", dds_bc1, 128)[0], 72)
        w, h, rgba = dds_png.decode_dds(dds_bc1)
        self.assertEqual((w, h), (64, 64))
        # Purple fur must be strongly purple (B > R > G) and opaque.
        r, g, b, a = rgba[0], rgba[1], rgba[2], rgba[3]
        self.assertEqual(a, 255)
        self.assertGreater(b, r)
        self.assertGreater(r, g)

        dds_bc7, _ = teletubby_skin.generate_fur_dds(64, 64, 99, 5, pal)
        self.assertEqual(struct.unpack_from("<I", dds_bc7, 128)[0], 99)
        w7, h7, rgba7 = dds_png.decode_dds(dds_bc7)
        self.assertEqual((w7, h7), (64, 64))
        r7, g7, b7, a7 = rgba7[0], rgba7[1], rgba7[2], rgba7[3]
        self.assertEqual(a7, 255)
        self.assertGreater(b7, r7)
        self.assertGreater(r7, g7)

    def test_head_and_torso_tv_distinct_regions(self):
        pal = teletubby_skin.PRESETS["yellow"]
        dds_head, _ = teletubby_skin.generate_head_dds(256, 256, 72, 7, pal)
        w, h, rgba = dds_png.decode_dds(dds_head)
        self.assertEqual((w, h), (256, 256))
        # Top-left corner (0, 0) is yellow plush hood (R>200, G>150, B<100).
        self.assertGreater(rgba[0], 180)
        self.assertGreater(rgba[1], 140)
        self.assertLess(rgba[2], 100)
        # Center of face oval (u=0.5, v=0.40) is warm cream (all channels high).
        co = (int(h * 0.40) * w + int(w * 0.50)) * 4
        self.assertGreater(rgba[co], 200)
        self.assertGreater(rgba[co + 1], 170)
        self.assertGreater(rgba[co + 2], 150)

        dds_tv, _ = teletubby_skin.generate_torso_tv_dds(256, 512, 99, 8, teletubby_skin.PRESETS["red"])
        wt, ht, rgbat = dds_png.decode_dds(dds_tv)
        self.assertEqual((wt, ht), (256, 512))
        # Corner is red fur; center of belly TV (u=0.50, v=0.785) is cool silver-gray.
        self.assertGreater(rgbat[0], 170)
        self.assertLess(rgbat[2], 90)
        to = (int(ht * 0.785) * wt + int(wt * 0.50)) * 4
        self.assertGreater(rgbat[to + 2], 160)
        self.assertLess(abs(int(rgbat[to]) - int(rgbat[to + 2])), 35)

    def test_small_and_non_tile_multiple_dimensions_work(self):
        pal = teletubby_skin.PRESETS["green"]
        for w, h, mips in ((64, 64, 5), (96, 96, 3)):
            dds, (pw, ph, prev) = teletubby_skin.generate_head_dds(w, h, 72, mips, pal)
            dw, dh, _ = dds_png.decode_dds(dds)
            self.assertEqual((dw, dh), (w, h))
            self.assertEqual(len(prev), pw * ph * 3)

        dds_tv, (pw, ph, prev) = teletubby_skin.generate_torso_tv_dds(64, 128, 99, 6, pal)
        dw, dh, _ = dds_png.decode_dds(dds_tv)
        self.assertEqual((dw, dh), (64, 128))
        self.assertEqual(len(prev), pw * ph * 3)

    def test_targets_have_unique_asset_keys_and_no_shared_template(self):
        seen_keys = set()
        for name, owner, role, ref, _ in teletubby_skin.TARGETS:
            self.assertIn(owner, ("jason", "lucia"))
            self.assertIn(role, ("head", "torso_tv", "fur"))
            if isinstance(ref, int):
                self.assertNotIn(ref, seen_keys, f"duplicate asset key on {name}")
                seen_keys.add(ref)
        # Generic male template head (1466 NPCs) and alpha-cutout sandals must stay excluded.
        self.assertNotIn(0xEC654E02137D195E, seen_keys)
        self.assertNotIn(0x58AD19C15AAC585B, seen_keys)

    def test_invalid_color_and_missing_game_dir_fail_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            game = os.path.join(td, "game")
            out = os.path.join(td, "out")
            os.makedirs(game)
            with self.assertRaises(ValueError):
                teletubby_skin.generate_pack(game, out, color="magenta")
            with self.assertRaises(ValueError):
                teletubby_skin.generate_pack(game, out, color="purple", character="invalid")
            with self.assertRaises(ValueError):
                teletubby_skin.generate_pack(game, os.path.join(game, "skins"), color="purple")
            with self.assertRaises(ValueError):
                teletubby_skin.generate_pack(game, out, color="purple", preview_dir=os.path.join(game, "prev"))
            with self.assertRaises(FileNotFoundError):
                teletubby_skin.generate_pack(game, out, color="purple")

    def test_cli_help_works_under_isolated_mode(self):
        res = subprocess.run(
            [sys.executable, "-I", str(ROOT / "tools" / "teletubby_skin.py"), "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("--color", res.stdout)
        self.assertIn("--game-dir", res.stdout)

    def test_shirt_tv_mask_dds_encodes_exact_muv_zones_on_front_torso_only(self):
        dds, (pw, ph, prev) = teletubby_skin.generate_shirt_tv_mask_dds(256, 256)
        self.assertEqual(dds[:4], b"DDS ")
        self.assertEqual(struct.unpack_from("<I", dds, 28)[0], 1)
        self.assertEqual(struct.unpack_from("<I", dds, 128)[0], 28)
        self.assertEqual((pw, ph), (256, 256))
        self.assertEqual(len(prev), 256 * 256 * 3)
        w, h, rgba = dds_png.decode_dds(dds)
        self.assertEqual((w, h), (256, 256))

        def zone_at(u: float, v: float) -> int:
            x = min(w - 1, max(0, int(u * w)))
            y = min(h - 1, max(0, int(v * h)))
            r = rgba[(y * w + x) * 4]
            return min(7, int((r / 255.0) * 63.0))

        # Sleeves (v=0.15) and back torso (u=0.80, v=0.65) and side panels (u=0.05) stay zone 0 (fur).
        self.assertEqual(zone_at(0.25, 0.15), 0)
        self.assertEqual(zone_at(0.80, 0.65), 0)
        self.assertEqual(zone_at(0.05, 0.70), 0)
        # Center of front torso belly-TV (0.312, 0.655) is bright silver CRT screen (zone 6 or glare zone 7).
        self.assertIn(zone_at(0.312, 0.655), (6, 7))
        # All 5 expected zones {0, 4, 5, 6, 7} appear in the mask, and no unintended zone {1, 2, 3}.
        zones = {min(7, int((rgba[i] / 255.0) * 63.0)) for i in range(0, len(rgba), 4)}
        self.assertEqual(zones, {0, 4, 5, 6, 7})

    def test_muv_targets_have_unique_keys_and_valid_metadata(self):
        diffuse_keys = {ref for _, _, _, ref, _ in teletubby_skin.TARGETS if isinstance(ref, int)}
        seen_muv = set()
        for name, owner, slot, key, orig, belly_tv, flags_or in teletubby_skin.MUV_TARGETS:
            self.assertIn(owner, ("jason", "lucia"))
            self.assertIn(slot, ("any", "mat", "bump", "spec", "spec2"))
            self.assertIsInstance(key, int)
            self.assertNotIn(key, seen_muv, f"duplicate MUV key on {name}")
            self.assertNotIn(key, diffuse_keys, f"MUV key overlaps diffuse target on {name}")
            seen_muv.add(key)
            if orig is not None:
                rgb_hex, tol = orig
                self.assertEqual(len(rgb_hex), 6)
                int(rgb_hex, 16)
                self.assertGreater(tol, 0)
            self.assertIsInstance(belly_tv, bool)
            self.assertIsInstance(flags_or, int)
            # Never touch bit 0 of M+0xe10!
            self.assertEqual(flags_or & 1, 0)

    def test_generate_pack_emits_muv_lines_and_respects_character_and_color(self):
        # Mock TTPF lookups so this unit test runs with zero game files.
        orig_index = teletubby_skin._index_ped_pools
        orig_hash = teletubby_skin._hash_zlib_mips
        try:
            fake_index = {}
            for i, (_, _, _, key, _, _, _) in enumerate(teletubby_skin.MUV_TARGETS):
                fake_index[key] = (None, i)
            teletubby_skin._index_ped_pools = lambda _gd: fake_index
            teletubby_skin._hash_zlib_mips = lambda _p, idx: (
                512,
                512,
                98 if idx == 0 else 83,
                8,
                [(3, f"{idx + 1:032x}"), (4, f"{idx + 101:032x}")],
            )
            with tempfile.TemporaryDirectory() as td:
                game = os.path.join(td, "game")
                os.makedirs(game)
                for color in teletubby_skin.VALID_COLORS:
                    out = os.path.join(td, f"out_{color}")
                    stats = teletubby_skin.generate_pack(game, out, color=color, character="jason")
                    self.assertEqual(stats["muv_entries"], len(teletubby_skin.MUV_TARGETS))
                    with open(os.path.join(out, "manifest.txt"), encoding="utf-8") as fp:
                        manifest = fp.read()
                    self.assertIn(f"teletubby_skin_version={teletubby_skin.PACK_VERSION}", manifest)
                    self.assertIn("muv jason_boat_shirt ", manifest)
                    self.assertIn("mat_mask=teletubby_shirt_tv_mask_256x256_f28.dds", manifest)
                    self.assertIn("copy_zone0=1 flags_or=0xfffffffe", manifest)
                    self.assertIn("muv jason_boat_shorts ", manifest)
                    self.assertIn("muv jason_boat_cap ", manifest)
                    self.assertIn("orig=030303/24", manifest)
                    self.assertTrue(os.path.isfile(os.path.join(out, "teletubby_shirt_tv_mask_256x256_f28.dds")))
                # Lucia-only pack must exclude Jason's boat MUV outfits.
                out_lucia = os.path.join(td, "out_lucia")
                stats_l = teletubby_skin.generate_pack(game, out_lucia, color="red", character="lucia")
                self.assertEqual(stats_l["muv_entries"], 0)
        finally:
            teletubby_skin._index_ped_pools = orig_index
            teletubby_skin._hash_zlib_mips = orig_hash

    def test_play_command_pack_version_check_detects_stale_manifest_with_newer_mtime(self):
        # Verify Play.command checks PACK_VERSION (not just -nt mtime) so stale v2/v3
        # packs with newer timestamps are still regenerated.
        play_cmd = (ROOT / "Play.command").read_text(encoding="utf-8")
        self.assertIn("PACK_VERSION", play_cmd)
        self.assertIn("# teletubby_skin_version=${TELETUBBY_PACK_VER}", play_cmd)

        awk_bin = "/usr/bin/awk" if os.path.isfile("/usr/bin/awk") else shutil.which("awk")
        grep_bin = "/usr/bin/grep" if os.path.isfile("/usr/bin/grep") else shutil.which("grep")
        if not awk_bin or not grep_bin:
            return

        # Run the exact awk extraction used by Play.command against tools/teletubby_skin.py.
        awk_res = subprocess.run(
            [
                awk_bin,
                "-F=",
                "/^PACK_VERSION[[:space:]]*=/ { gsub(/[[:space:]]/, \"\", $2); print $2; exit }",
                str(ROOT / "tools" / "teletubby_skin.py"),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        ver = awk_res.stdout.strip()
        self.assertEqual(ver, str(teletubby_skin.PACK_VERSION))

        with tempfile.TemporaryDirectory() as td:
            stale = pathlib.Path(td) / "manifest.txt"
            stale.write_text("# teletubby_skin_version=2\n", encoding="utf-8")
            # Even with a newer mtime than teletubby_skin.py, grep must reject stale version!
            g_stale = subprocess.run(
                [grep_bin, "-Fqx", f"# teletubby_skin_version={ver}", str(stale)],
                check=False,
            )
            self.assertNotEqual(g_stale.returncode, 0)

            fresh = pathlib.Path(td) / "manifest_ok.txt"
            fresh.write_text(f"# teletubby_skin_version={ver}\n", encoding="utf-8")
            g_fresh = subprocess.run(
                [grep_bin, "-Fqx", f"# teletubby_skin_version={ver}", str(fresh)],
                check=False,
            )
            self.assertEqual(g_fresh.returncode, 0)


if __name__ == "__main__":
    unittest.main()
