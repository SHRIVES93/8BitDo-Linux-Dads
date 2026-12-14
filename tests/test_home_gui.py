"""Home keeps one setup plan and routes manual work without writing preferences."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


class TroubleshootCallbacks(unittest.TestCase):
    def test_overview_does_not_scan_optional_decky_installation(self):
        try:
            from src.button_buddy import gui
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        app = gui.App.__new__(gui.App)
        app.busy = False
        app.fixes = Mock()
        app.fixes.winfo_children.return_value = []
        app.run = Mock()
        with patch.object(gui.doctor, "report") as report:
            app.diagnose()
            app.run.call_args.args[1]()
            report.assert_called_once_with(include_decky=False)


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class HomeTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.settings = Path(home.name) / "config"
        settings = patch.object(config, "CONFIG", self.settings)
        settings.start()
        self.addCleanup(settings.stop)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = gui.App(self.root, None)
        self.root.update()

    def test_home_and_manual_routes_do_not_apply_setup(self):
        app = self.app
        self.assertEqual([app.hub.tab(t, "text") for t in app.hub.tabs()],
                         ["Home", "Customize", "Troubleshoot"])
        self.assertTrue(app.quick.pane.winfo_ismapped())
        self.assertTrue(app.quick.submit.instate(["disabled"]))
        with patch.object(app, "run") as run:
            app.quick.skip.invoke()
            self.root.update()
            self.assertTrue(app.pages["USB & receiver"].winfo_ismapped())
            app.open_settings("Bluetooth")
            self.root.update()
            self.assertTrue(app.pages["Bluetooth"].winfo_ismapped())
            app.repair("Home")
            self.root.update()
            self.assertTrue(app.quick.pane.winfo_ismapped())
            run.assert_not_called()
        self.assertFalse(self.settings.exists())
        self.assertFalse(self.settings.with_name("setup-seen").exists())

    def test_review_apply_and_recheck_without_tour_state(self):
        from src.button_buddy import quicksetup

        quick = self.app.quick
        self.app.run = lambda label, work, done: done(work())
        quick.go(2, check=False)
        plan = quicksetup.Plan(port="1-9", choices=(("1-9", "2dc8:2031"),), actions=["Install KScreen"])
        with patch.object(quicksetup, "check", return_value=plan), \
                patch.object(quicksetup, "apply", return_value=quicksetup.Plan()) as apply:
            quick.retry.invoke()
            apply.assert_not_called()
            self.assertIn("Install KScreen", quick.report.get("1.0", "end"))
            quick.submit.invoke()
            apply.assert_called_once_with(plan)
            self.assertTrue(quick.submit.instate(["disabled"]))
            self.assertFalse(self.settings.exists())
            self.assertFalse(self.settings.with_name("setup-seen").exists())

    def test_wizard_keeps_wake_controls_in_home_and_finish_does_not_claim_a_test(self):
        quick = self.app.quick
        with patch.object(quick, "check"), patch.object(self.app, "run") as run:
            quick.forward()
            self.root.update()
            self.assertEqual(quick.step, 1)
            self.assertTrue(quick.wake.pane.winfo_ismapped())
            self.assertEqual(self.app.hub.select(), str(self.app.home))
            quick.forward()
            quick.forward()
            self.assertEqual(quick.step, 3)
            quick.forward()
            self.assertTrue(quick.finished)
            self.assertIn("still need your test results", quick.test_summary.cget("text"))
            run.assert_not_called()
        self.assertFalse(self.settings.exists())

    def test_tv_zoom_preserves_selected_device_options_and_applies_only_that_port(self):
        from src.button_buddy.gui import quick_setup, usb_wake
        from tests.test_usb_wake_gui import device

        quick = self.app.quick
        self.app.run = lambda label, work, done: done(work())
        selected = device("1-9.2")
        quick.go(1, check=False)
        with patch.object(quick_setup, "command", return_value=[device("1-9.1"), selected]), \
                patch.object(quick_setup.bluetooth, "connected_controllers", return_value=[]), \
                patch.object(usb_wake, "command") as write:
            quick.scan_devices()
            quick.device_table.selection_set("1-9.2")
            quick.select_device()
            quick.wake.remember.set("0")
            quick.wake.parents.set("1")
            for percent in (100, max(125, self.app.zoom.tv), 200):
                with self.subTest(zoom=percent):
                    self.app.zoom.set_percent(percent)
                    self.root.update()
                    self.assertEqual(quick.device_table.selection(), ("1-9.2",))
                    self.assertEqual(quick.wake.remember.get(), "0")
                    self.assertEqual(quick.wake.parents.get(), "1")
                    quick.content.reveal(quick.wake.toggle)
                    self.root.update()
                    viewport = quick.content.canvas
                    y = quick.wake.toggle.winfo_rooty() - viewport.winfo_rooty()
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(y + quick.wake.toggle.winfo_height(), viewport.winfo_height())
            quick.wake.toggle.invoke()
            write.assert_called_once_with("wake", "1-9.2", "--state", "enabled", "--id", "2dc8:2031",
                                          "--graphical", "--apply", "--parents")
        self.assertFalse(self.settings.exists())
