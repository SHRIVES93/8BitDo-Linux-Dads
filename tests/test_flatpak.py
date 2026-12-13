"""Check the companion's metadata and scope without needing a Linux desktop."""
import ast
import configparser
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree


HERE = Path(__file__).resolve().parents[1] / "packaging/flatpak"
APP_ID = "io.github.SHRIVES93.ButtonBuddy.Guide"


class FlatpakGuideTests(unittest.TestCase):
    def test_identifiers_match(self):
        entry = configparser.ConfigParser()
        entry.read(HERE / (APP_ID + ".desktop"), encoding="utf-8")
        app = entry["Desktop Entry"]
        meta = ElementTree.parse(HERE / (APP_ID + ".metainfo.xml"))
        self.assertEqual(meta.findtext("id"), APP_ID)
        self.assertEqual(meta.find("developer").get("id"), "io.github.shrives93")
        self.assertEqual(meta.findtext("launchable"), APP_ID + ".desktop")
        self.assertEqual(meta.findtext("name"), app["Name"])
        self.assertEqual(app["Icon"], APP_ID)
        self.assertEqual(app["Exec"], "button-buddy")

    def test_only_wayland_permission(self):
        script = (HERE / "build.sh").read_text()
        flags = re.findall(r"flatpak build-finish (.*)", script)
        self.assertEqual(flags, ['--socket=wayland --command=button-buddy "$work/app"'])
        guide = (HERE / "companion.py").read_text()
        ast.parse(guide)
        self.assertNotIn("flatpak-spawn", guide)
        self.assertNotIn("subprocess", guide)
