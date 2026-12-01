#!/usr/bin/env python3
"""Game-free checks for the opt-in M1 UMA candidate."""
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class M1UmaProfileTests(unittest.TestCase):
    def test_shell_syntax(self):
        for path in ("Play.command", "scripts/m1-uma-profile.sh"):
            subprocess.run(["bash", "-n", str(ROOT / path)], check=True)

    def test_profile_restores_guards(self):
        env = dict(os.environ, VICTORY_WAIT_RESIDENT="0",
                   VICTORY_THIN="1", VICTORY_TEXTURE_NO_WAIT="1",
                   VICTORY_LIST_FAST="1", VICTORY_THIN_THREADS="10",
                   VICTORY_RENDER_SCALE="0.5", VICTORY_TEXTURE_ROOM_PERCENT="55")
        cmd = 'source "$1"; m1_uma_profile; m1_uma_report; printf "%s\\n" "$VICTORY_RENDER_SCALE" "$VICTORY_TEXTURE_ROOM_PERCENT" "${VICTORY_THIN_THREADS-unset}"'
        result = subprocess.run(["bash", "-c", cmd, "_", str(ROOT / "scripts/m1-uma-profile.sh")],
                                env=env, text=True, capture_output=True, check=True)
        for expected in ("VICTORY_M1_MAPPING_BATCH=1", "VICTORY_WAIT_RESIDENT=1", "VICTORY_THIN=0",
                         "VICTORY_TEXTURE_NO_WAIT=0", "VICTORY_LIST_FAST=0",
                         "VICTORY_SKIP_TABLED_MIRROR=0", "VICTORY_LIST_VIEWS_PERSIST=0",
                         "VICTORY_LATE_WAIT_LISTS=1024", "VICTORY_VIEW_THREADS=4"):
            self.assertIn(expected, result.stdout.splitlines())
        self.assertEqual(result.stdout.splitlines()[-3:], ["0.5", "55", "unset"])

    def test_requires_performance_runtime(self):
        result = subprocess.run(["bash", str(ROOT / "Play.command"), "--m1-uma", "--check"],
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--macos-perf", result.stderr)


if __name__ == "__main__":
    unittest.main()
