"""Exercise XDG Steam launchers in a disposable config home, without launching Steam."""
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import config, console_steam as login, startup, steam


class ConsoleSteamTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, HOME=str(self.home), XDG_CONFIG_DIRS=str(self.home / "system")))
        stack.enter_context(patch.object(config, "CONFIG", self.home / ".config/resume-display/config"))
        stack.enter_context(patch.object(steam, "running_steam", return_value=None))
        self.which = stack.enter_context(patch.object(steam.shutil, "which", side_effect=lambda name: "/usr/bin/" + name))
        stack.enter_context(patch.object(steam, "capture", return_value="installed"))
        self.path = self.home / ".config/autostart" / login.ENTRY

    def test_native_read_only_review_then_restore_without_steam(self):
        plan = login.inspect()
        self.assertEqual(plan["state"], "available")
        self.assertFalse(self.path.parent.exists())
        self.assertFalse(config.CONFIG.exists())
        login.apply(plan, False)
        self.assertIn('Exec="/usr/bin/steam" steam://open/bigpicture\n', self.path.read_text())
        self.assertFalse(config.CONFIG.exists())
        self.assertFalse(startup.launcher().exists())
        self.which.side_effect = None
        self.which.return_value = None
        saved = login.inspect()
        self.assertEqual(saved["state"], "managed")
        login.apply(saved, True)
        self.assertFalse(self.path.exists())
        self.assertEqual(login.inspect()["state"], "unavailable")

    def test_flatpak_preferences_and_login_repair_are_independent(self):
        config.save({"STEAM_CLIENT": "flatpak", "START_STEAM": "0"}, track=False)
        before = config.CONFIG.read_bytes()
        startup._write(startup.launcher(), startup.entry(), create=True)
        login.apply(login.inspect(), False)
        self.assertIn('Exec="/usr/bin/flatpak" run com.valvesoftware.Steam steam://open/bigpicture\n',
                      self.path.read_text())
        self.assertEqual(config.CONFIG.read_bytes(), before)
        config.save({"STEAM_CLIENT": "native"}, track=False)
        login.apply(login.inspect(), True)
        self.assertTrue(startup.enabled())

    def test_conflicts_and_edited_files_are_preserved(self):
        plan = login.inspect()
        self.path.parent.mkdir(parents=True)
        for name in ("steam.desktop", "games.desktop", login.ENTRY):
            foreign = self.path.with_name(name)
            foreign.write_text("[Desktop Entry]\nExec=steam -silent\n")
            self.assertEqual(login.inspect()["state"], "unavailable")
            with self.assertRaises(ValueError):
                login.apply(plan, False)
            self.assertEqual(foreign.read_text(), "[Desktop Entry]\nExec=steam -silent\n")
            foreign.unlink()
        login.apply(plan, False)
        saved = login.inspect()
        self.path.write_text(self.path.read_text() + "Hidden=true\n")
        self.assertEqual(login.inspect()["state"], "unavailable")
        with self.assertRaises(ValueError):
            login.apply(saved, True)
        self.assertTrue(self.path.read_text().endswith("Hidden=true\n"))

    def test_disabled_user_entry_masks_system_autostart(self):
        system = self.home / "system/autostart/steam.desktop"
        system.parent.mkdir(parents=True)
        system.write_text("[Desktop Entry]\nExec=steam -silent\n")
        self.assertEqual(login.inspect()["state"], "unavailable")
        hidden = self.path.with_name(system.name)
        hidden.parent.mkdir(parents=True)
        hidden.write_text("[Desktop Entry]\nHidden=true\n")
        login.apply(login.inspect(), False)
        self.assertEqual(hidden.read_text(), "[Desktop Entry]\nHidden=true\n")
        self.assertEqual(system.read_text(), "[Desktop Entry]\nExec=steam -silent\n")

    def test_symlinks_do_not_redirect_changes(self):
        plan = login.inspect()
        other = self.home / "other"
        other.mkdir()
        self.path.parent.parent.mkdir()
        self.path.parent.symlink_to(other)
        with self.assertRaises(ValueError):
            login.apply(plan, False)
        self.assertEqual(list(other.iterdir()), [])
        self.path.parent.unlink()
        login.apply(plan, False)
        saved = login.inspect()
        original = self.path.rename(other / "saved")
        self.path.symlink_to(original)
        with self.assertRaises(ValueError):
            login.apply(saved, True)
        self.assertTrue(self.path.is_symlink())
        self.assertTrue(original.is_file())
