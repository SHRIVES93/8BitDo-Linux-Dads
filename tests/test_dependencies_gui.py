"""Exercise dependency setup in virtual Tk without touching a package manager."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


class DependencyCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import dependency_panel
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.module = dependency_panel
        self.panel = dependency_panel.DependencyPanel.__new__(dependency_panel.DependencyPanel)
        for name in ("app", "check_btn", "install_btn", "copy_btn", "decky_check_btn",
                     "decky_guide_btn", "plugin_guide_btn", "write", "write_decky"):
            setattr(self.panel, name, Mock())
        self.panel.app.run.side_effect = lambda label, work, done: done(work())
        self.panel.options = {}
        self.panel.report = {"ready": False, "can_install": True, "packages": ("bluez",),
                             "command": "button-buddy deps --apply", "summary": "Missing BlueZ"}
        self.panel.package_plan_valid = False
        self.panel.decky_report = None

    def test_package_result_never_waits_for_or_runs_optional_scan(self):
        with patch.object(self.module.decky, "report") as decky:
            self.panel.run("Checking tools", lambda: self.panel.report)
        decky.assert_not_called()
        self.assertTrue(self.panel.package_plan_valid)
        self.panel.write.assert_called_once_with("Missing BlueZ")
        self.panel.install_btn.state.assert_called_with(["!disabled"])

    def test_optional_failure_keeps_invalid_package_plan_and_error_text(self):
        plan = self.panel.report
        with patch.object(self.module.decky, "report", side_effect=OSError("private/path")):
            self.panel.run("Checking Decky")
        self.assertIs(self.panel.report, plan)
        self.assertFalse(self.panel.package_plan_valid)
        self.panel.write.assert_not_called()
        self.assertEqual(self.panel.decky_report["loader"], "unknown")
        self.assertNotIn("private/path", self.panel.write_decky.call_args.args[0])
        self.panel.install_btn.state.assert_called_with(["disabled"])
        self.panel.copy_btn.state.assert_called_with(["!disabled"])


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
        self.app.open_system_checks()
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
        self.app.open_settings("Bluetooth")
        self.root.update()
        self.assertTrue(self.app.pages["Bluetooth"].winfo_ismapped())
        self.assertEqual(self.app.hub.winfo_manager(), "pack")
        self.decky.assert_not_called()

    def test_changing_selection_invalidates_plan(self):
        self.app.open_system_checks("display")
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

    def test_returning_to_system_checks_keeps_feature_choices(self):
        self.app.open_system_checks("display")
        self.panel.options["bluetooth"].invoke()
        self.app.open_settings("Bluetooth")
        self.app.open_system_checks()
        self.assertEqual(self.panel.selection(), ("gui", "display"))
        self.assertEqual(self.app.hub.select(), str(self.app.help))
        self.assertEqual(self.app.help_tabs.select(), str(self.panel.pane))
        self.assertEqual(self.app.hub.winfo_manager(), "pack")

    def test_auth_failure_preserves_terminal_fallback(self):
        self.confirm.return_value = True
        self.backend.install.side_effect = RuntimeError("Authentication cancelled")
        self.app.open_system_checks()
        self.panel.install_btn.invoke()
        self.assertIn("Authentication cancelled", self.panel.summary.get("1.0", "end"))
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.assertTrue(self.panel.copy_btn.instate(["!disabled"]))
        failed_report = self.panel.summary.get("1.0", "end")
        self.panel.decky_check_btn.invoke()
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.assertEqual(self.panel.summary.get("1.0", "end"), failed_report)
        self.panel.check_btn.invoke()
        self.assertTrue(self.panel.install_btn.instate(["!disabled"]))

    def test_missing_decky_does_not_block_ready_desktop_or_install_it(self):
        self.backend.check.return_value = dict(ready=True, can_install=False, packages=(),
                                               command="", summary="All tools available")
        self.app.open_system_checks()
        self.decky.assert_not_called()
        self.assertIsNone(self.panel.decky_report)
        self.panel.decky_check_btn.invoke()
        self.assertTrue(self.panel.report["ready"])
        self.assertEqual(self.panel.decky_report["loader"], "missing")
        self.assertIn("All tools available", self.panel.summary.get("1.0", "end"))
        self.assertIn("Optional", self.panel.decky_summary.get("1.0", "end"))
        self.assertTrue(self.panel.install_btn.instate(["disabled"]))
        self.backend.install.assert_not_called()
        self.browser.assert_not_called()

    def test_decky_recheck_preserves_package_plan_and_updates_plugin_status(self):
        from src.button_buddy import decky

        self.app.open_system_checks()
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
        self.app.open_system_checks()
        self.panel.decky_check_btn.invoke()
        self.assertEqual(self.panel.report, self.missing)
        self.assertEqual(self.panel.decky_report["loader"], "unknown")
        self.assertTrue(self.panel.install_btn.instate(["!disabled"]))
        self.assertNotIn("private/path", self.panel.decky_summary.get("1.0", "end"))
