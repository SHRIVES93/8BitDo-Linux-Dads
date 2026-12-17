"""Exercise the Steam grid integration in a temporary user profile."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from src.button_buddy import plex_art as art


class PlexArtTests(unittest.TestCase):
    def setUp(self):
        profile = tempfile.TemporaryDirectory()
        self.addCleanup(profile.cleanup)
        self.config = Path(profile.name)
        self.grid = self.config / "grid"
        self.appid = 4000000100

    def check_png(self, path, size):
        png = path.read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", png[16:24]), size)
        start = png.index(b"IDAT")
        length = int.from_bytes(png[start - 4:start], "big")
        raw = zlib.decompress(png[start + 4:start + 4 + length])
        self.assertEqual(len(raw), (size[0] + 1) * size[1])

    def test_local_pngs_and_undo(self):
        self.assertEqual(art.inspect(self.config, self.appid)["state"], "available")
        self.assertFalse(self.grid.exists())
        art.apply(self.config, self.appid, False)
        self.check_png(art.icon(self.config, self.appid), (256, 256))
        self.check_png(self.grid / "4000000100.png", (920, 344))
        self.check_png(self.grid / "4000000100p.png", (600, 900))
        self.check_png(self.grid / "4000000100_hero.png", (1920, 620))
        self.assertEqual(art.inspect(self.config, self.appid)["state"], "managed")
        art.apply(self.config, self.appid, True)
        self.assertFalse(list(self.grid.iterdir()))

    def test_existing_shortcut_and_foreign_extensions(self):
        self.grid.mkdir()
        original = self.grid / "4000000100p.jpg"
        original.write_bytes(b"cover")
        hero = self.grid / "4000000100_hero.png"
        hero.symlink_to(original)
        art.apply(self.config, self.appid, False, include_icon=False)
        self.assertFalse(art.icon(self.config, self.appid).exists())
        self.assertFalse((self.grid / "4000000100p.png").exists())
        self.assertTrue((self.grid / "4000000100.png").is_file())
        art.apply(self.config, self.appid, True, include_icon=False)
        self.assertTrue(hero.is_symlink())
        self.assertEqual(original.read_bytes(), b"cover")
        (self.grid / "4000000100.JPG").touch()
        self.assertEqual(art.inspect(self.config, self.appid, include_icon=False)["state"], "already")

    def test_edits_and_replacements_survive(self):
        art.apply(self.config, self.appid, False)
        path = self.grid / "4000000100p.png"
        modified = b"X" + path.read_bytes()[1:]
        path.write_bytes(modified)
        hero = self.grid / "4000000100_hero.png"
        replacement = self.grid / "replacement.png"
        replacement.write_bytes(hero.read_bytes())
        replacement.replace(hero)
        art.apply(self.config, self.appid, True)
        self.assertEqual(path.read_bytes(), modified)
        self.assertTrue(hero.exists())
        self.assertFalse(art.icon(self.config, self.appid).exists())

    def test_refuse_symlinked_folder_and_preserve_competing_writer(self):
        other = self.config / "elsewhere"
        other.mkdir()
        self.grid.symlink_to(other)
        self.assertEqual(art.inspect(self.config, self.appid)["state"], "unavailable")
        art.apply(self.config, self.appid, False)
        self.assertFalse(list(other.iterdir()))
        self.grid.unlink()
        conflict = self.grid / "4000000100.png"

        def competing_write(slot):
            conflict.write_bytes(b"custom")
            return b"new"

        with patch.object(art, "_render", side_effect=competing_write):
            self.assertIn("Couldn’t", art.apply(self.config, self.appid, False))
        self.assertEqual(conflict.read_bytes(), b"custom")
