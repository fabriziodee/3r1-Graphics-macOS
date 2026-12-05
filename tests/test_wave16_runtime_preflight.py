"""Synthetic-only provider discovery regression tests."""

import importlib.util
import os
import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "wave16",
    Path(__file__).resolve().parents[1]
    / "scripts/wave16_runtime_preflight.py",
)
wave16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wave16)


class RuntimeProviderTests(unittest.TestCase):

    def test_missing_providers(self):
        with tempfile.TemporaryDirectory() as folder:
            result = wave16.discover(
                folder,
                apps=[Path(folder) / "missing.app"],
            )
            self.assertFalse(any(
                p["available"] for p in result["providers"]
            ))

    def test_wine_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            wine = Path(folder) / "synthetic-wine"
            wine.touch()

            with patch.object(
                wave16.os, "access", return_value=True
            ):
                result = wave16.discover(
                    folder, wine_path=str(wine), apps=[]
                )

            self.assertTrue(
                result["providers"][0]["available"]
            )

    def test_non_executable_wine(self):
        with tempfile.TemporaryDirectory() as folder:
            wine = Path(folder) / "synthetic-wine"
            wine.touch()

            with patch.object(
                wave16.os, "access", return_value=False
            ):
                result = wave16.discover(
                    folder, wine_path=str(wine), apps=[]
                )

            self.assertFalse(
                result["providers"][0]["available"]
            )

    def test_crossover(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder) / "Synthetic.app"
            wine = app / (
                "Contents/SharedSupport/CrossOver/bin/wine"
            )
            wine.parent.mkdir(parents=True)
            wine.touch()

            with (app / "Contents/Info.plist").open("wb") as f:
                plistlib.dump(
                    {"CFBundleShortVersionString": "1.0-test"}, f
                )

            with patch.object(
                wave16.os, "access", return_value=True
            ):
                result = wave16.inspect_crossover(app)

            self.assertTrue(result["available"])
            self.assertEqual(result["version"], "1.0-test")

    def test_d3dmetal_complete_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            external = root / "lib64/apple_gptk/external"
            framework = external / "D3DMetal.framework"

            (framework / "Resources").mkdir(parents=True)
            (framework / "D3DMetal").touch()

            with (
                framework / "Resources/Info.plist"
            ).open("wb") as f:
                plistlib.dump(
                    {"CFBundleShortVersionString": "synthetic"}, f
                )

            self.assertFalse(
                wave16.inspect_d3dmetal(root)["available"]
            )

            (external / "libd3dshared.dylib").touch()

            self.assertTrue(
                wave16.inspect_d3dmetal(root)["available"]
            )

    def test_invalid_plist(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Info.plist"
            path.write_bytes(b"invalid")
            self.assertEqual(
                wave16.plist_version(path), "unknown"
            )

    def test_detection_is_not_execution(self):
        result = wave16.discover(Path.home(), apps=[])

        for key in (
            "gameplay_ready",
            "provenance_verified",
            "runtime_executed",
            "runtime_modified",
        ):
            self.assertFalse(result[key])

        self.assertEqual(
            result["compatibility_loader"], "not-verified"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
