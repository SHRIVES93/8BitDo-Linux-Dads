"""Pinned lifecycle baseline downloads never expose unchecked package bytes."""
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("baseline", Path(__file__).with_name("fetch_native_baseline.py"))
baseline = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(baseline)


class NativeBaselineTests(unittest.TestCase):
    def test_digest_and_size_are_verified_before_exposing_package(self):
        payload = b"native package fixture"
        manifest = {"release_tag": "v0.30.1", "assets": {"deb": {"name": "fixture.deb",
                    "size": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}}}
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(baseline.urllib.request, "urlopen", return_value=io.BytesIO(payload)) as opened:
                package = baseline.fetch("deb", temporary, manifest)
            self.assertEqual(package.read_bytes(), payload)
            self.assertEqual(list(Path(temporary).iterdir()), [package])
            self.assertEqual(opened.call_args.args[0], baseline.RELEASES + "v0.30.1/fixture.deb")

    def test_mismatch_or_interrupted_transfer_leaves_no_package(self):
        for remote in (b"short", b"x" * 100, b"wrong digest", OSError("connection closed")):
            with self.subTest(remote=remote), tempfile.TemporaryDirectory() as temporary:
                manifest = {"release_tag": "v0.30.1", "assets": {"deb": {
                    "name": "fixture.deb", "size": 12, "sha256": "0" * 64}}}
                options = ({"side_effect": remote} if isinstance(remote, OSError)
                           else {"return_value": io.BytesIO(remote)})
                with patch.object(baseline.urllib.request, "urlopen", **options):
                    with self.assertRaises((ValueError, OSError)):
                        baseline.fetch("deb", temporary, manifest)
                self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_invalid_manifest_cannot_select_arbitrary_paths_or_tags(self):
        for key, value in (("name", "../package.deb"), ("size", baseline.MAX_PACKAGE + 1),
                           ("sha256", "unverified")):
            manifest = {"release_tag": "v0.30.1", "assets": {"deb": {
                "name": "fixture.deb", "size": 12, "sha256": "0" * 64}}}
            manifest["assets"]["deb"][key] = value
            with patch.object(baseline.urllib.request, "urlopen") as opened:
                with self.assertRaises(ValueError):
                    baseline.fetch("deb", "unused", manifest)
                opened.assert_not_called()
