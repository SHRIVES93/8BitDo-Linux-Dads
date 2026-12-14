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

    def test_overview_keeps_power_on_assessment_separate_from_enabled_linux_wake(self):
        try:
            from src.button_buddy import gui
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        from tests.test_power_on_gui import assessment

        app = gui.App.__new__(gui.App)
        app.busy = False
        app.fixes = Mock()
        app.fixes.winfo_children.return_value = []
        app.health, app.notice = Mock(), Mock()
        app.run = lambda _label, work, done: done(work())
        data = {"distribution": "Fixture", "desktop": "Plasma", "session": "wayland",
                "watcher": "active", "listener": "active", "guidance": [],
                "usb": [{"id": "2dc8:2031", "gamepad": True, "wake": "enabled"}],
                "power_on": assessment("unknown")}
        with patch.object(gui.doctor, "report", return_value=data), \
                patch.object(gui.doctor, "repairs", return_value=[]), \
                patch.object(gui.power_on_check, "describe", return_value="Shutdown support remains unknown") as describe:
            app.diagnose()
        describe.assert_called_once_with(data["power_on"])
        text = app.health.insert.call_args.args[1]
        self.assertIn("wake enabled", text)
        self.assertIn("Shutdown support remains unknown", text)
        self.assertIn("Local checks complete. Test the controller separately.", text)
        self.assertNotIn("Checks passed", text)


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
        self.assertEqual(app.controllers.phase, "catalog")
        self.assertTrue(app.controllers.pane.winfo_ismapped())
        self.assertFalse(app.quick.pane.winfo_ismapped())
        self.assertTrue(app.quick.submit.instate(["disabled"]))
        app.controllers.open_setup()
        self.root.update()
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
        from src.button_buddy.gui import quick_setup
        from tests.test_usb_wake_gui import device

        quick = self.app.quick
        self.app.controllers.open_setup()
        self.app.run = lambda label, work, done: done(work())
        with patch.object(quick_setup, "command", return_value=[device()]), \
                patch.object(quick_setup.bluetooth, "connected_controllers", return_value=[]):
            quick.scan_devices()
        quick.device_table.selection_set("1-9")
        quick.select_device()
        quick.go(2, check=False)
        plan = quicksetup.Plan(port="1-9", identity="2dc8:2031", actions=["Install KScreen"])
        ready = quicksetup.Plan(port="1-9", identity="2dc8:2031")
        with patch.object(quicksetup, "check", return_value=plan), \
                patch.object(quicksetup, "apply", return_value=ready) as apply:
            quick.retry.invoke()
            apply.assert_not_called()
            self.assertIn("Install KScreen", quick.report.get("1.0", "end"))
            quick.submit.invoke()
            apply.assert_called_once_with(plan)
            self.assertTrue(quick.submit.instate(["disabled"]))
            self.assertEqual(quick.step, 3)
            self.assertFalse(self.settings.exists())
            self.assertFalse(self.settings.with_name("setup-seen").exists())

    def test_wizard_keeps_wake_controls_in_home_and_finish_does_not_claim_a_test(self):
        quick = self.app.quick
        self.app.controllers.open_setup()
        with patch.object(quick, "check"), patch.object(self.app, "run") as run:
            quick.forward()
            self.assertEqual(quick.step, 0)
            self.assertTrue(quick.next.instate(["disabled"]))
            quick.go(1, check=False)
            self.root.update()
            self.assertEqual(quick.step, 1)
            self.assertTrue(quick.wake.pane.winfo_ismapped())
            self.assertFalse(quick.wake.options.winfo_ismapped())
            self.assertEqual(self.app.hub.select(), str(self.app.home))
            quick.skip_wake.invoke()
            quick.forward()
            self.assertEqual(quick.step, 3)
            quick.forward()
            self.assertTrue(quick.finished)
            self.assertIn("Not tested", quick.test_summary.cget("text"))
            self.assertNotIn("Worked", quick.test_summary.cget("text"))
            run.assert_not_called()
        self.assertFalse(self.settings.exists())

    def test_answers_survive_navigation_refresh_and_zoom_but_reset_for_a_different_device(self):
        from src.button_buddy.gui import quick_setup
        from tests.test_usb_wake_gui import device

        quick = self.app.quick
        self.app.controllers.open_setup()
        devices = [device("1-9.1"), device("1-9.2")]
        self.app.run = lambda label, work, done: done(work())
        with patch.object(quick_setup, "command", return_value=devices), \
                patch.object(quick_setup.bluetooth, "connected_controllers", return_value=[]):
            quick.scan_devices()
            quick.device_table.selection_set("1-9.1")
            quick.select_device()
            quick.go(3, check=False)
            quick.outcomes.yes.invoke()
            quick.outcomes.next.invoke()
            quick.outcomes.no.invoke()
            self.assertEqual(quick.outcomes.answers["input"], "yes")
            self.assertEqual(quick.outcomes.answers["trigger"], "no")
            quick.outcomes.yes.invoke()
            self.assertEqual(quick.outcomes.answers["trigger"], "yes")
            answered = quick.outcomes.answers.copy()
            quick.go(2, check=False)
            quick.go(3, check=False)
            for percent in (100, max(125, self.app.zoom.tv), 200, 400):
                with self.subTest(zoom=percent):
                    self.app.zoom.set_percent(percent)
                    self.root.update()
                    self.assertEqual(quick.outcomes.answers, answered)
                    self.assertEqual(quick.target["port"], "1-9.1")
            quick.scan_devices()
            self.assertEqual(quick.outcomes.answers, answered)
            quick.go(0, check=False)
            quick.device_table.selection_set("1-9.2")
            quick.select_device()
            self.assertEqual(quick.target["port"], "1-9.2")
            self.assertTrue(all(value is None for value in quick.outcomes.answers.values()))
            self.assertEqual(quick.outcomes.target["port"], "1-9.2")
        self.assertFalse(self.settings.exists())

    def test_tv_zoom_preserves_selected_adapter_and_enables_only_its_wake_path(self):
        from src.button_buddy.gui import quick_setup, usb_wake
        from tests.test_usb_wake_gui import configured, device, hub

        quick = self.app.quick
        self.app.controllers.open_setup()
        self.app.run = lambda label, work, done: done(work())
        selected = device("1-9.2", parents=[hub("1-9")])
        ready = configured("1-9.2", parents=[hub("1-9", state="enabled")], include_parents=True)
        quick.go(1, check=False)
        with patch.object(quick_setup, "command", side_effect=[[device("1-9.1"), selected],
                                                               [device("1-9.1"), ready]]), \
                patch.object(quick_setup.bluetooth, "connected_controllers", return_value=[]), \
                patch.object(usb_wake, "command") as write, patch.object(quick, "check_tv"):
            quick.scan_devices()
            self.assertEqual(quick.device_table.selection(), ())
            quick.device_table.selection_set("1-9.2")
            quick.select_device()
            for percent in (100, max(125, self.app.zoom.tv), 200, 400):
                with self.subTest(zoom=percent):
                    self.app.zoom.set_percent(percent)
                    self.root.update()
                    self.assertEqual(quick.device_table.selection(), ("1-9.2",))
                    self.assertEqual(quick.next.cget("text"), "Use this adapter and enable wake")
                    self.assertTrue(quick.next.winfo_ismapped())
                    self.assertFalse(quick.wake.options.winfo_ismapped())
            quick.next.invoke()
            write.assert_called_once_with("wake", "1-9.2", "--state", "enabled", "--id", "2dc8:2031",
                                          "--graphical", "--apply", "--persist", "--parents")
            self.assertEqual(quick.step, 2)
            self.assertIn("enabled and saved", quick.wake_summary.cget("text"))
        self.assertFalse(self.settings.exists())
