"""Exercise the Setup AppImage dispatcher without running a native installer."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class SetupImageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "Button Buddy"
        self.image = self.base / "AppRun"
        self.image.parent.mkdir()
        self.image.write_bytes((Path(__file__).resolve().parents[1] / "packaging/appimage/AppRun").read_bytes())
        for path in ("payload/install.sh", "payload/uninstall.sh", "payload/bin/8bitdo-linux",
                     ".local/lib/8bitdo-linux/bin/8bitdo-linux"):
            script = self.base / path
            script.parent.mkdir(parents=True, exist_ok=True)
            script.write_text('#!/bin/sh\necho ' + path + '\nprintf "<%s>\\n" "$@"\n')
            script.chmod(0o755)
        link = self.base / ".local/bin/8bitdo-linux"
        link.parent.mkdir(parents=True)
        link.symlink_to(self.base / ".local/lib/8bitdo-linux/bin/8bitdo-linux")

    def invoke(self, *args):
        return subprocess.check_output(["bash", str(self.image), *args], text=True,
                                       env=dict(os.environ, HOME=str(self.base)),
                                       stdin=subprocess.DEVNULL).splitlines()

    def test_durable_paths(self):
        cmd = ".local/lib/8bitdo-linux/bin/8bitdo-linux"
        self.assertEqual(self.invoke(), [cmd, "<gui>"])
        self.assertEqual(self.invoke("shortcut", "install"), [cmd, "<shortcut>", "<install>"])

    def test_explicit_install_and_standalone_version(self):
        self.assertEqual(self.invoke("--install", "--check"), ["payload/install.sh", "<--check>"])
        self.assertEqual(self.invoke("--version"), ["payload/bin/8bitdo-linux", "<--version>"])
