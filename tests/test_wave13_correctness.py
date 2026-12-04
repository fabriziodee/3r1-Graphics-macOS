"""Wave 13 game-free structural regression tests (not GPU validation)."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PERF = ROOT / "docs/graphics-v5-macos-perf.patch"
W13 = ROOT / "docs/graphics-v5-wave13-correctness.patch"
HEADER = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")

def hunks(path):
    name = None
    h = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("diff --git "):
            if h is not None:
                yield h
                h = None
            name = line.split(" b/", 1)[1]
        elif line.startswith("@@ "):
            if h is not None:
                yield h
            m = HEADER.match(line)
            if not m:
                raise AssertionError(line)
            h = (name, int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1), [])
        elif h is not None and line[:1] in (" ", "+", "-"):
            h[5].append(line)
    if h is not None:
        yield h

def sides(h):
    rows = h[5]
    old = [row[1:] for row in rows if row[0] != "+"]
    new = [row[1:] for row in rows if row[0] != "-"]
    if len(old) != h[2] or len(new) != h[4]:
        raise AssertionError((h[:5], len(old), len(new)))
    return old, new

class Wave13Tests(unittest.TestCase):
    def test_patch_matches_wave12_postimage(self):
        maps = {}
        for h in hunks(PERF):
            _, new = sides(h)
            lines = maps.setdefault(h[0], {})
            lines.update({h[3] + i: line for i, line in enumerate(new)})
        changes = list(hunks(W13))
        self.assertEqual(len({h[0] for h in changes}), 3)
        for h in changes:
            old, _ = sides(h)
            for i, line in enumerate(old):
                self.assertEqual(maps[h[0]].get(h[1] + i), line, (h[0], h[1] + i))
        if not shutil.which("git"):
            return
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            before = {}
            for name in {h[0] for h in changes}:
                known = maps[name]
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                payload = "\n".join(known.get(i, "// sparse fixture") for i in range(1, max(known) + 1)) + "\n"
                p.write_bytes(payload.encode("utf-8"))
                before[name] = p.read_bytes()
            for args in (["--check"], [], ["--reverse", "--check"], ["--reverse"]):
                # Preserve the LF fixture bytes even on Windows runners with autocrlf=true.
                subprocess.run(
                    ["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "apply", *args, str(W13)],
                    cwd=root, check=True, capture_output=True,
                )
            for name, payload in before.items():
                self.assertEqual((root / name).read_bytes(), payload)

    def test_safety_changes_are_present(self):
        patch = W13.read_text(encoding="utf-8")
        added = "\n".join(line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++"))
        self.assertIn("queue.Wait(&fence.0, need) }.is_err()", added)
        self.assertIn("tile_sync_failed", added)
        self.assertIn("done == u64::MAX || done < 1", added)
        self.assertIn("CreateDescriptorHeap", added)
        self.assertIn("-    const RING: usize = 8;", patch)
        self.assertNotIn("PRIMARY_QUEUE", added)

    def test_profile_isolation(self):
        if os.name != "posix" or not shutil.which("bash"):
            self.skipTest("POSIX Bash required for launcher profile")
        common = ROOT / "scripts/graphics-v5-common.sh"
        def profile(perf, wave, wave14=0):
            result = subprocess.run(
                ["bash", "-c", 'source "$1"; select_runtime_profile "$2" "$3" "$4"; printf "%s\\n%s\\n" "$STATE" "$PATCHES"', "_", str(common), str(perf), str(wave), str(wave14)],
                env={**os.environ, "GRAPHICS_V5_HOME": "/synthetic/base"},
                check=True, capture_output=True, text=True,
            ).stdout.splitlines()
            return result
        plain, perf, wave = profile(0, 0), profile(1, 0), profile(1, 1)
        self.assertEqual(plain[0], "/synthetic/base")
        self.assertEqual(perf[0], "/synthetic/base-macos-perf")
        self.assertEqual(wave[0], "/synthetic/base-macos-perf-wave13")
        self.assertEqual(wave[1], perf[1] + " docs/graphics-v5-wave13-correctness.patch")
        self.assertNotIn("wave13", plain[1])
        new_path, new_patches = profile(1, 0, 1)
        self.assertEqual(new_path, "/synthetic/base-macos-perf-wave14")
        self.assertEqual(new_patches.split(), wave[1].split() + [
            "docs/graphics-wave14.1-scheduler.patch",
            "docs/graphics-wave13.9.2-scheduler.patch",
            "docs/graphics-wave13.9.3-adaptive-budget.patch",
            "docs/graphics-wave13.9.4-fence-wait.patch",
            "docs/graphics-wave13.9.5-alias-textures.patch",
            "docs/graphics-wave14-warm-summary.patch",
        ])
        for name in new_patches.split():
            self.assertTrue((ROOT / name).is_file(), name)
        for filename in ("Setup.command", "Play.command"):
            content = (ROOT / filename).read_text(encoding="utf-8")
            self.assertIn("--wave13) MACOS_PERF=1; WAVE13=1;", content)
            self.assertIn('select_runtime_profile "$MACOS_PERF" "$WAVE13" "$WAVE14"', content)

if __name__ == "__main__":
    unittest.main()
