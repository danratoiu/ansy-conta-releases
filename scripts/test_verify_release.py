import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import verify_release as v

def manifest(version, content):
    return {"version": version, "url": v.RAW + f"ansy-conta-setup-{version}.exe",
            "size": len(content), "sha256": hashlib.sha256(content).hexdigest()}

class FakeResponse(io.BytesIO):
    status = 200

class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.old = manifest("10.91", b"old")
        self.new = manifest("10.92", b"new")
        (self.root / v.validate(self.old)[0]).write_bytes(b"old")
        (self.root / v.validate(self.new)[0]).write_bytes(b"new")
    def tearDown(self):
        self.temp.cleanup()
    def test_correct_staged_release(self):
        with patch.object(v.urllib.request, "urlopen", return_value=FakeResponse(b"new")) as get:
            v.check(self.root, self.new, self.old)
            self.assertEqual(get.call_args.args[0].full_url, self.new["url"])
    def test_spaced_name_only(self):
        (self.root / v.validate(self.new)[0]).rename(self.root / "Ansy Conta Setup 10.92.exe")
        with self.assertRaisesRegex(ValueError, "Missing regular file"):
            v.check(self.root, self.new, self.old)
    def test_public_404(self):
        with patch.object(v.urllib.request, "urlopen", side_effect=urllib.error.HTTPError(self.new["url"], 404, "Not Found", None, None)):
            with self.assertRaises(urllib.error.HTTPError):
                v.check(self.root, self.new, self.old)
    def test_public_bad_hash(self):
        with patch.object(v.urllib.request, "urlopen", return_value=FakeResponse(b"bad")):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                v.check(self.root, self.new, self.old)
    def test_public_bad_size(self):
        with patch.object(v.urllib.request, "urlopen", return_value=FakeResponse(b"xx")):
            with self.assertRaisesRegex(ValueError, "byte count or SHA-256"):
                v.check(self.root, self.new, self.old)
    def test_outgoing_installer_must_remain(self):
        (self.root / v.validate(self.old)[0]).unlink()
        with self.assertRaisesRegex(ValueError, "Missing regular file"):
            v.check(self.root, self.new, self.old)
    def test_same_version_cannot_change_bytes(self):
        changed = manifest("10.91", b"changed")
        (self.root / v.validate(changed)[0]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "immutable"):
            v.check(self.root, changed, self.old)
    def test_stage_without_promotion(self):
        with patch.object(v.urllib.request, "urlopen", return_value=FakeResponse(b"old")):
            v.check(self.root, self.old, self.old)
    def test_wrong_url(self):
        self.new["url"] = "https://example.com/installer.exe"
        with self.assertRaisesRegex(ValueError, "Catalog URL"):
            v.check(self.root, self.new, self.old)

if __name__ == "__main__":
    unittest.main()
