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
        self.decky = self.mock(gui.dependency_panel.decky, "report")
        self.decky.return_value = {"loader": "missing", "plugin": "missing", "plugin_version": None}
        self.browser = self.mock(gui.dependency_panel.webbrowser, "open")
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
        self.panel.decky_check_btn.invoke()
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.panel.check_btn.invoke()
        self.assertTrue(self.panel.install_btn.instate(["!disabled"]))

    def test_missing_decky_does_not_block_ready_desktop_or_install_it(self):
        self.backend.check.return_value = dict(ready=True, can_install=False, packages=(),
                                               command="", summary="All tools available")
        self.app.deps_btn.invoke()
        self.assertTrue(self.panel.report["ready"])
        self.assertEqual(self.panel.decky_report["loader"], "missing")
        self.assertIn("All tools available", self.panel.summary.get("1.0", "end"))
        self.assertIn("Optional", self.panel.decky_summary.get("1.0", "end"))
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.backend.install.assert_not_called()
        self.browser.assert_not_called()

    def test_decky_recheck_preserves_package_plan_and_updates_plugin_status(self):
        from src.button_buddy import decky

        self.app.deps_btn.invoke()
        plan = self.panel.report
        self.decky.return_value = {"loader": "running", "plugin": "installed", "plugin_version": "0.1.0"}
        self.panel.decky_check_btn.invoke()
        self.assertIs(self.panel.report, plan)
        self.backend.check.assert_called_once()
        self.assertTrue(self.panel.install_btn.instate(["!disabled"]))
        self.assertIn("0.1.0", self.panel.decky_summary.get("1.0", "end"))
        self.assertEqual(self.panel.decky_report["loader"], "running")
        self.panel.decky_guide_btn.invoke()
        self.browser.assert_called_once_with(decky.DECKY_GUIDE_URL)
        self.panel.plugin_guide_btn.invoke()
        self.browser.assert_called_with(decky.PLUGIN_GUIDE_URL)

    def test_decky_failure_is_unknown_and_does_not_erase_package_result(self):
        self.decky.side_effect = OSError("private/path")
        self.app.deps_btn.invoke()
        self.assertEqual(self.panel.report, self.missing)
        self.assertEqual(self.panel.decky_report["loader"], "unknown")
        self.assertTrue(self.panel.install_btn.instate(["!disabled"]))
        self.assertNotIn("private/path", self.panel.decky_summary.get("1.0", "end"))
