"""Check distributed bytes and reject incomplete or privileged plugin bundles."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile


SPEC = importlib.util.spec_from_file_location("decky_package", Path(__file__).with_name("package.py"))
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class DeckyPackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "plugin"
        self.output = self.root / "out"
        for name in build.REQUIRED:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("example\n")
        (self.source / "package.json").write_text(json.dumps({"name": "button-buddy", "version": "0.1.0"}))
        (self.source / "plugin.json").write_text(json.dumps({"name": "Button Buddy", "flags": []}))

    def test_exact_archive_is_reproducible_and_has_verifiable_checksum(self):
        for name in ("node_modules/private.js", "tests/fixture.py", "src/index.tsx", "secret.txt"):
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Do not distribute this file.")
        (self.source / "bridge.py").write_text("# Included adapter\n")
        archive = build.package(self.source, self.output)
        first = archive.read_bytes()
        for path in self.source.rglob("*"):
            os.utime(path, (1700000000, 1700000000))
        self.assertEqual(build.package(self.source, self.output).read_bytes(), first)
        self.assertEqual(build.verify(archive), archive)
        with zipfile.ZipFile(archive) as zipped:
            self.assertEqual(set(zipped.namelist()), {build.PREFIX + name for name in (*build.REQUIRED, "bridge.py")})
            self.assertEqual(zipped.read("ButtonBuddy/bridge.py"), b"# Included adapter\n")

    def test_missing_bundle_does_not_replace_previous_artifact(self):
        archive = build.package(self.source, self.output)
        original = archive.read_bytes()
        (self.source / "dist/index.js").unlink()
        with self.assertRaises(ValueError):
            build.package(self.source, self.output)
        self.assertEqual(archive.read_bytes(), original)

    def test_root_plugin_and_symlinked_sources_are_rejected(self):
        (self.source / "plugin.json").write_text(json.dumps({"name": "Button Buddy", "flags": ["root"]}))
        with self.assertRaisesRegex(ValueError, "root flags"):
            build.package(self.source, self.output)
        (self.source / "plugin.json").write_text(json.dumps({"name": "Button Buddy", "flags": []}))
        (self.source / "main.py").unlink()
        (self.source / "main.py").symlink_to(self.source / "LICENSE")
        with self.assertRaisesRegex(ValueError, "regular plugin file"):
            build.package(self.source, self.output)

    def test_checksum_corruption_and_extra_files_fail_verification(self):
        archive = build.package(self.source, self.output)
        archive.with_suffix(".zip.sha256").write_text("wrong\n")
        with self.assertRaisesRegex(ValueError, "checksum"):
            build.verify(archive)
        build.package(self.source, self.output)
        with zipfile.ZipFile(archive, "a") as zipped:
            zipped.writestr("ButtonBuddy/../../unexpected", "bad")
        with self.assertRaisesRegex(ValueError, "layout"):
            build.verify(archive)


if __name__ == "__main__":
    unittest.main()
