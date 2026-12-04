"""Synthetic-only regression tests for local runtime checkpoints."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "runtime_checkpoint", Path(__file__).resolve().parents[1] / "scripts/runtime_checkpoint.py")
checkpoint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checkpoint)

class RuntimeCheckpointTests(unittest.TestCase):
    def test_capture_and_detect_changed_runtime(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            runtime = root / "synthetic-runtime.bin"
            launcher = root / "synthetic-launcher.sh"
            runtime.write_bytes(b"synthetic runtime")
            launcher.write_text("echo synthetic\n")
            target = root / "checkpoint"
            checkpoint.capture(target, "loading", [runtime, launcher])
            self.assertEqual(checkpoint.verify(target), 0)
            runtime.write_bytes(b"changed")
            self.assertEqual(checkpoint.verify(target), 1)
            self.assertEqual((target / "000-synthetic-runtime.bin").read_bytes(), b"synthetic runtime")
            with self.assertRaises(ValueError):
                checkpoint.capture(target, "loading", [runtime])

    def test_reject_git_worktree(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".git").mkdir()
            with self.assertRaises(ValueError):
                checkpoint.local_checkpoint(root / "checkpoint")

    def test_corrupt_snapshot_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "synthetic.bin"
            source.write_bytes(b"synthetic")
            target = root / "checkpoint"
            checkpoint.capture(target, "menu", [source])
            (target / "000-synthetic.bin").write_bytes(b"corrupted")
            self.assertEqual(checkpoint.verify(target), 1)

if __name__ == "__main__":
    unittest.main()
