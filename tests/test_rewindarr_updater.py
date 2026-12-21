import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import sync_rewindarr_upstream as sync


class RewindarrUpdaterTests(unittest.TestCase):
    def test_rejects_prereleases(self):
        with self.assertRaises(ValueError):
            sync.semver("5.22.0-beta.1")

    def test_verifies_both_platforms(self):
        responses = [{"token": "x"}, {"manifests": [
            {"platform": {"os": "linux", "architecture": "amd64"}},
        ]}]
        with patch.object(sync, "fetch_json", side_effect=responses):
            with self.assertRaises(RuntimeError):
                sync.verify_image("5.22.0")

    def test_update_only_after_image_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.yaml"
            changelog = Path(directory) / "CHANGELOG.md"
            config.write_text('version: "5.21.0"\n', encoding="utf-8")
            changelog.write_text('# Changelog\n\n## 5.21.0\n', encoding="utf-8")
            with patch.object(sync, "CONFIG", config), patch.object(sync, "CHANGELOG", changelog), \
                 patch.object(sync, "latest_release", return_value="5.22.0"), \
                 patch.object(sync, "verify_image", side_effect=RuntimeError("missing image")):
                with self.assertRaises(RuntimeError):
                    sync.main()
                self.assertIn('5.21.0', config.read_text(encoding="utf-8"))
            with patch.object(sync, "CONFIG", config), patch.object(sync, "CHANGELOG", changelog), \
                 patch.object(sync, "latest_release", return_value="5.22.0"), \
                 patch.object(sync, "verify_image"):
                self.assertEqual(sync.main(), 0)
                self.assertIn('version: "5.22.0"', config.read_text(encoding="utf-8"))
                self.assertIn('## 5.22.0', changelog.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
