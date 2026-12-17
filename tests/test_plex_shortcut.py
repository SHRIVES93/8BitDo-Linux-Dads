"""Binary fixtures for Plex shortcuts in a temporary Steam account."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import plex_shortcut as shortcut

HEADER = b"\x00shortcuts\x00"
END = b"\x08\x08"
OTHER = (b"\x000\x00\x02appid\x00\x08\x08\x00\x89\x01appname\x00A game\x00"
         b"\x01Exe\x00/game\x00\x01unknown\x00\xff\x08\x08\x00"
         b"\x00tags\x00\x010\x00favorite\x00\x08\x08")
EXISTING = (b"\x001\x00\x02appid\x00\xaa\xbb\xcc\xdd\x01appname\x00Plex HTPC\x00"
            b'\x01Exe\x00"/usr/bin/flatpak"\x00\x01LaunchOptions\x00"run" "--branch=stable" '
            b'"--arch=x86_64" "--command=Plex" "tv.plex.PlexHTPC"\x00\x00tags\x00\x08\x08')


class PlexShortcutTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Path(folder.name).resolve() / "config"
        self.config.mkdir()
        self.path = self.config / "shortcuts.vdf"
        self.icon = self.config / "grid" / "2835549907_pudgypad.png"

    def review(self, state):
        plan = shortcut.inspect(self.config, self.icon)
        self.assertEqual(plan["state"], state)
        self.assertNotIn(str(self.config), json.dumps(plan))
        return plan

    def apply(self, plan, undo=False):
        shortcut.apply(self.config, self.icon, plan, undo)

    def test_fresh_account_add_verify_undo_and_keep_backup(self):
        plan = self.review("available")
        self.assertEqual(list(self.config.iterdir()), [])
        self.assertEqual(plan["appid"], 2835549907)
        self.apply(plan)
        saved = self.path.read_bytes()
        self.assertTrue(saved.startswith(HEADER + b"\x000\x00\x02appid\x00" + (2835549907).to_bytes(4, "little")))
        self.assertIn(b'\x01Exe\x00"/usr/bin/flatpak"\x00', saved)
        self.assertIn(b"\x01LaunchOptions\x00run tv.plex.PlexHTPC\x00", saved)
        self.assertIn(b"\x01icon\x00" + os.fsencode(self.icon) + b"\x00", saved)
        self.assertTrue(saved.endswith(b"\x00tags\x00\x08\x08" + END))
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(ValueError):
            self.apply(plan)
        self.apply(self.review("managed"), undo=True)
        self.assertEqual(self.path.read_bytes(), HEADER + END)
        backup, = self.config.glob("shortcuts.vdf.pudgypad-*.bak")
        self.assertEqual(backup.read_bytes(), saved)
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.review("available")

    def test_undo_after_steam_updates_playtime_and_adds_another_shortcut(self):
        before = HEADER + OTHER + END
        self.path.write_bytes(before)
        self.apply(self.review("available"))
        saved = self.path.read_bytes()
        self.assertTrue(saved.startswith(HEADER + OTHER + b"\x001\x00"))
        updated = saved[:-2].replace(b"AppName", b"appname").replace(b"\x01sortas\x00\x00", b"")
        updated = updated.replace(b"LastPlayTime\x00" + bytes(4), b"LastPlayTime\x00\x07\x08\x00\x90")
        another = OTHER.replace(b"\x000\x00", b"\x002\x00", 1).replace(b"game", b"other")
        current = updated + another + END
        self.path.write_bytes(current)
        self.apply(self.review("managed"), undo=True)
        self.assertEqual(self.path.read_bytes(), HEADER + OTHER + another + END)
        self.assertCountEqual([f.read_bytes() for f in self.config.glob("*.bak")], [before, current])
        self.review("available")

    def test_existing_flatpak_with_flags_or_native_app_keeps_its_actual_grid_key(self):
        for entry in (EXISTING, EXISTING.replace(b"Plex HTPC", b"Media"),
                      EXISTING.replace(b"/usr/bin/flatpak", b"/snap/bin/plex-htpc")):
            with self.subTest(entry=entry):
                original = HEADER + OTHER + entry + END
                self.path.write_bytes(original)
                plan = self.review("already")
                self.assertEqual(plan["appid"], 0xddccbbaa)
                for undo in (True, False):
                    with self.assertRaises(ValueError):
                        self.apply(plan, undo)
                self.assertEqual(self.path.read_bytes(), original)
                self.assertEqual(list(self.config.iterdir()), [self.path])
        self.path.write_bytes(HEADER + EXISTING.replace(b"Plex HTPC", b"Plex").replace(
            b"tv.plex.PlexHTPC", b"tv.plex.PlexDesktop") + END)
        self.review("available")

    def test_ambiguous_and_edited_entries_are_preserved(self):
        for entry in (OTHER.replace(b"A game", b"PLEX HTPC"),
                      EXISTING.replace(b"\xaa\xbb\xcc\xdd", b"\x01\x02\x03\x04"),
                      EXISTING + EXISTING.replace(b"\x001\x00", b"\x002\x00", 1),
                      OTHER.replace(b"\x08\x08\x00\x89", b"\xaa\xbb\xcc\xdd") + EXISTING):
            self.path.write_bytes(HEADER + entry + END)
            self.assertIsNone(self.review("already")["appid"])
        self.path.write_bytes(HEADER + END)
        self.apply(self.review("available"))
        saved = self.path.read_bytes()
        for original, modified in ((b"run tv.", b"run --custom tv."), (b"_pudgypad", b"_custom"),
                                   (b"tags\x00", b"tags\x00\x010\x00favorite\x00"),
                                   (b"sortas\x00", b"sortas\x00Movies")):
            changed = saved.replace(original, modified)
            self.path.write_bytes(changed)
            with self.assertRaises(ValueError):
                self.apply(self.review("already"), undo=True)
            self.assertEqual(self.path.read_bytes(), changed)

    def test_collisions_malformed_and_oversize_files_block_edits(self):
        plan = self.review("available")
        collision = OTHER.replace(b"\x08\x08\x00\x89", shortcut.APPID.to_bytes(4, "little"))
        for data in (b"", b"bad", HEADER + OTHER, HEADER + OTHER + END + END, HEADER + OTHER + OTHER + END,
                     HEADER + b"\x000\x00\x02appid\x00" + END, HEADER + collision + END,
                     HEADER + OTHER.replace(b"\x01unknown", b"\x03unknown") + END,
                     HEADER + OTHER.replace(b"\x01unknown", b"\x01AppName") + END):
            with self.subTest(data=data):
                self.path.write_bytes(data)
                self.review("unavailable")
                with self.assertRaises(ValueError):
                    self.apply(plan)
                self.assertEqual(self.path.read_bytes(), data)
        self.path.write_bytes(HEADER + OTHER + END)
        with patch.object(shortcut, "_MAX_BYTES", 32):
            self.review("unavailable")

    def test_refuses_redirected_paths_and_special_files(self):
        plan = self.review("available")
        other = self.config.parent / "other"
        other.write_bytes(HEADER + END)
        for create in (lambda: self.path.symlink_to(other), lambda: os.link(other, self.path),
                       lambda: os.mkfifo(self.path)):
            create()
            self.review("unavailable")
            with self.assertRaises(ValueError):
                self.apply(plan)
            self.path.unlink()
        self.assertEqual(other.read_bytes(), HEADER + END)
        real = self.config.rename(self.config.parent / "real")
        self.config.symlink_to(real)
        self.review("unavailable")
        self.assertFalse(self.path.exists())

    def test_rechecks_review_and_preserves_concurrent_edits(self):
        self.path.write_bytes(HEADER + END)
        plan = self.review("available")
        self.path.write_bytes(HEADER + OTHER + END)
        with self.assertRaises(ValueError):
            self.apply(plan)
        plan = self.review("available")
        stage = shortcut._stage

        def race(folder, data, suffix):
            staged = stage(folder, data, suffix)
            if suffix == ".bak":
                self.path.write_bytes(HEADER + EXISTING + END)
            return staged

        with patch.object(shortcut, "_stage", side_effect=race), self.assertRaises(ValueError):
            self.apply(plan)
        self.assertEqual(self.path.read_bytes(), HEADER + EXISTING + END)
        self.assertFalse(list(self.config.glob("*.tmp")))

    def test_backup_failure_never_replaces_original(self):
        self.path.write_bytes(HEADER + OTHER + END)
        plan = self.review("available")
        with patch.object(os, "fsync", side_effect=[None, OSError("disk full")]), self.assertRaises(OSError):
            self.apply(plan)
        self.assertEqual(self.path.read_bytes(), HEADER + OTHER + END)
        self.assertEqual(list(self.config.iterdir()), [self.path])
