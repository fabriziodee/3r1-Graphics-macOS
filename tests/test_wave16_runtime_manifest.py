"""Original synthetic data only."""

import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "manifest_engine",
    Path(__file__).resolve().parents[1]
    / "scripts/wave16_runtime_manifest.py",
)

engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)


class ManifestTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.path = Path(self.temp.name) / "synthetic.txt"
        self.path.write_bytes(b"synthetic component")

        self.manifest = {
            "schema_version": 1,
            "components": [{
                "id": "synthetic",
                "path": str(self.path.resolve()),
                "sha256": hashlib.sha256(
                    b"synthetic component"
                ).hexdigest(),
            }],
        }

    def test_correct_hash(self):
        result = engine.verify_manifest(self.manifest)
        self.assertTrue(result["integrity_pass"])

    def test_modified_component(self):
        self.path.write_bytes(b"modified")
        result = engine.verify_manifest(self.manifest)

        self.assertFalse(result["integrity_pass"])
        self.assertEqual(
            result["components"][0]["status"],
            "hash-mismatch",
        )

    def test_missing_component(self):
        self.path.unlink()
        result = engine.verify_manifest(self.manifest)
        self.assertFalse(result["integrity_pass"])

    def test_invalid_hash(self):
        self.manifest["components"][0]["sha256"] = "invalid"

        with self.assertRaises(ValueError):
            engine.verify_manifest(self.manifest)

    def test_duplicate_component(self):
        self.manifest["components"].append(
            self.manifest["components"][0].copy()
        )

        with self.assertRaises(ValueError):
            engine.verify_manifest(self.manifest)

    def test_empty_manifest(self):
        self.manifest["components"] = []

        with self.assertRaises(ValueError):
            engine.verify_manifest(self.manifest)

    def test_relative_path_rejected(self):
        self.manifest["components"][0]["path"] = "relative.txt"

        with self.assertRaises(ValueError):
            engine.verify_manifest(self.manifest)

    def test_unknown_schema(self):
        self.manifest["schema_version"] = 999

        with self.assertRaises(ValueError):
            engine.verify_manifest(self.manifest)

    def test_integrity_is_not_provenance(self):
        result = engine.verify_manifest(self.manifest)

        self.assertTrue(result["integrity_pass"])

        for key in (
            "provenance_verified",
            "compatibility_verified",
            "gameplay_ready",
            "runtime_executed",
            "runtime_modified",
        ):
            self.assertFalse(result[key])

    def test_no_path_disclosure(self):
        result = engine.verify_manifest(self.manifest)
        self.assertNotIn(str(self.path), str(result))


if __name__ == "__main__":
    unittest.main(verbosity=2)
