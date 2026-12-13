"""Exercise dependency setup in virtual Tk without touching a package manager."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class DependencyPanelTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.backend = self.mock(gui.dependency_panel, "dependencies")
        self.backend.features.return_value = ("gui", "bluetooth")
        self.missing = dict(ready=False, can_install=True, packages=("bluez", "bluez-utils"),
                            command="8bitdo-linux deps --apply", summary="Missing bluez and bluez-utils")
        self.backend.check.return_value = self.missing
        self.confirm = self.mock(gui.messagebox, "askyesno")
        self.confirm.return_value = False
        with patch.object(config, "CONFIG", Path(tmp.name) / "config"), patch.object(gui.App, "scan_usb"):
            self.app = gui.App(self.root, None)
        self.app.run = lambda label, work, done: done(work())
        self.panel = self.app.setup
        self.root.update()

    def mock(self, target, name):
        patcher = patch.object(target, name)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_confirm_one_plan_then_recheck(self):
        self.backend.check.assert_not_called()
        self.app.deps_btn.invoke()
        self.backend.check.assert_called_once_with(("gui", "bluetooth"))
        self.confirm.assert_not_called()
        self.assertIn(self.missing["summary"], self.panel.summary.get("1.0", "end"))
        self.panel.install_btn.invoke()
        self.assertIn("bluez, bluez-utils", self.confirm.call_args.args[1])
        self.assertEqual(self.confirm.call_args.kwargs["default"], "no")
        self.backend.install.assert_not_called()
        self.confirm.return_value = True
        self.backend.install.return_value = dict(ready=True, can_install=False, packages=(),
                                                command="", summary="All tools available")
        self.panel.install_btn.invoke()
        self.backend.install.assert_called_once_with(("gui", "bluetooth"), self.missing["packages"])
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.assertTrue(self.panel.copy_btn.instate(["disabled"]))
        self.assertIn("All tools available", self.panel.summary.get("1.0", "end"))
        self.app.deps_btn.invoke()
        self.assertEqual(self.app.tabs.winfo_manager(), "pack")

    def test_changing_selection_invalidates_plan(self):
        self.app.toggle_dependencies("display")
        self.backend.check.assert_called_once_with(("gui", "bluetooth", "display"))
        self.panel.options["bluetooth"].invoke()
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.assertTrue(self.panel.copy_btn.instate(["disabled"]))
        self.backend.check.return_value = dict(self.missing, can_install=False)
        self.panel.check_btn.invoke()
        self.backend.check.assert_called_with(("gui", "display"))
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.panel.copy_btn.invoke()
        self.assertEqual(self.root.clipboard_get(), self.missing["command"])
        self.backend.install.assert_not_called()

    def test_auth_failure_preserves_terminal_fallback(self):
        self.confirm.return_value = True
        self.backend.install.side_effect = RuntimeError("Authentication cancelled")
        self.app.deps_btn.invoke()
        self.panel.install_btn.invoke()
        self.assertIn("Authentication cancelled", self.panel.summary.get("1.0", "end"))
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.assertTrue(self.panel.copy_btn.instate(["!disabled"]))
        self.assertTrue(self.app.deps_btn.instate(["!disabled"]))
        self.panel.check_btn.invoke()
        self.assertTrue(self.panel.install_btn.instate(["!disabled"]))
