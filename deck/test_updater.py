import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import updater


def release(version, digest, draft=False):
    tag = "deck-link-v" + version
    url = f"https://github.com/{updater.REPO}/releases/download/{tag}/Deck-Link-{version}-SteamOS.zip"
    return {"tag_name": tag, "draft": draft, "assets": [{"browser_download_url": url, "digest": "sha256:" + digest}]}


class UpdateTest(unittest.TestCase):
    def test_selects_newest_version_with_expected_asset(self):
        releases = [release("0.1.0-beta.9", "a" * 64), release("0.1.0-beta.10", "b" * 64),
                    release("9.0.0", "a" * 64, draft=True)]
        self.assertEqual(updater.select_release(releases)[1], "0.1.0-beta.10")

    def test_activation_requires_complete_verified_bundle(self):
        version = "0.1.0-beta.3"
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            for name in updater.FILES:
                archive.writestr(name, version if name == "VERSION" else "test")
        data = output.getvalue()

        with tempfile.TemporaryDirectory() as temporary, patch.object(updater, "ROOT", Path(temporary)):
            import json
            def metadata(digest):
                return json.dumps([release(version, digest)]).encode()

            with patch.object(updater, "fetch", side_effect=[metadata("a" * 64), data]):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    updater.update()
            self.assertFalse((updater.ROOT / "current").exists())

            with patch.object(updater, "fetch", side_effect=[metadata(hashlib.sha256(data).hexdigest()), data]):
                self.assertTrue(updater.update())
            self.assertEqual((updater.ROOT / "current/VERSION").read_text(), version)
            self.assertEqual((updater.ROOT / "current/askpass").stat().st_mode & 0o777, 0o755)


if __name__ == "__main__":
    unittest.main()
