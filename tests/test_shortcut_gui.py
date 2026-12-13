"""Exercise the wizard with real Tk widgets and no desktop or Steam changes."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class ShortcutWizardTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        with patch.object(config, "CONFIG", Path(tmp.name) / "config"), patch.object(gui.App, "scan_usb"):
            self.app = gui.App(self.root, None)
        self.app.run = lambda label, work, done: done(work())
        self.wizard = self.app.shortcut_wizard
        self.backend = self.mock(gui.shortcut_wizard, "shortcut")
        self.confirm = self.mock(gui.messagebox, "askyesno")
        self.confirm.return_value = False
        self.root.update()

    def mock(self, target, name):
        patcher = patch.object(target, name)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def enter(self, state="available", legacy=False):
        self.backend.inspect.return_value = dict(state=state, key="Ctrl+Alt+Shift+R",
                                                 message=state, legacy=legacy)
        self.app.open_settings("Shortcut")
        self.root.update()
        self.backend.inspect.assert_called_once_with("Ctrl+Alt+Shift+R")
        self.backend.install.assert_not_called()

    def test_recheck_create_map_and_remove(self):
        self.enter()
        w = self.wizard
        w.create.invoke()
        self.backend.install.assert_not_called()
        key = "Ctrl+Alt+Shift+T"
        w.key.set(key)
        w.key.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertTrue(w.create.instate(["disabled"]))
        w.check()
        self.backend.inspect.assert_called_with(key)
        self.confirm.return_value = True
        self.backend.install.return_value = dict(state="installed", key=key, message="Installed", legacy=False)
        w.create.invoke()
        self.backend.install.assert_called_once_with(key)
        self.assertEqual(w.step, 1)
        self.assertIn(key, w.chord.cget("text"))
        self.assertIn("Shift and T", w.commands.cget("text"))
        self.backend.open_steam.return_value = "Opened Steam"
        w.open_steam()
        self.backend.open_steam.assert_called_once_with()
        w.show(2)
        self.assertIn(key, w.keyboard_test.cget("text"))
        w.show(0)
        self.assertTrue(w.delete.instate(["!disabled"]))
        self.confirm.return_value = False
        w.delete.invoke()
        self.backend.remove.assert_not_called()
        self.confirm.return_value = True
        self.backend.remove.return_value = dict(state="available", key=key, message="Removed", legacy=False)
        w.delete.invoke()
        self.backend.remove.assert_called_once_with()
        self.assertTrue(w.delete.instate(["disabled"]))

    def test_existing_script_can_skip_registration(self):
        self.enter("conflict", legacy=True)
        w = self.wizard
        self.assertIn("refresh-tv.sh", w.feedback.cget("text"))
        for state in ("conflict", "changed", "blocked"):
            w.display_result(dict(self.backend.inspect.return_value, state=state))
            self.assertTrue(w.create.instate(["disabled"]))
            self.assertTrue(w.delete.instate(["disabled"]))
        w.existing.invoke()
        self.assertEqual(w.step, 0)
        self.confirm.return_value = True
        w.existing.invoke()
        self.assertEqual(w.step, 1)
        self.backend.install.assert_not_called()
        self.backend.remove.assert_not_called()
        self.backend.open_steam.assert_not_called()
