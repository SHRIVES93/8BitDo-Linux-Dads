"""Test first-run choices without changing a player's desktop."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


class GuidePreferenceTests(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import guide
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.guide = guide
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.settings = Path(home.name) / "user/config"
        self.template = Path(home.name) / "example"
        self.marker = self.settings.with_name("setup-seen")
        self.template.write_text("RESUME_DELAY=5\n")

    def visible(self):
        return self.guide.first_run(self.settings, self.template, self.marker)

    def test_both_install_methods_and_existing_settings(self):
        self.assertTrue(self.visible())
        self.assertFalse(self.marker.parent.exists())
        self.settings.parent.mkdir()
        self.settings.write_bytes(self.template.read_bytes())
        self.assertTrue(self.visible())
        self.settings.write_text("RESUME_DELAY=3\n")
        self.assertFalse(self.visible())
        self.assertEqual(self.settings.read_text(), "RESUME_DELAY=3\n")

    def test_dismiss_preserves_existing_files(self):
        self.guide.dismiss(self.marker)
        self.assertFalse(self.visible())
        self.assertFalse(self.settings.exists())
        self.marker.write_text("existing")
        self.guide.dismiss(self.marker)
        self.assertEqual(self.marker.read_text(), "existing")


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class SetupGuideTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.settings = Path(home.name) / "config"
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        with patch.object(config, "CONFIG", self.settings), patch.object(gui.App, "scan_usb"):
            self.app = gui.App(self.root, None)
        self.guide = self.app.guide
        self.root.update()

    def test_quick_setup_first_and_switch_to_manual(self):
        quick = self.guide.quick
        self.assertTrue(quick.pane.winfo_ismapped())
        self.assertTrue(quick.submit.instate(["disabled"]))
        quick.advanced.invoke()
        self.root.update()
        self.assertTrue(self.guide.walkthrough.winfo_ismapped())
        self.assertFalse(self.settings.exists())

    def test_review_apply_and_recheck(self):
        from src.button_buddy import quicksetup
        quick = self.guide.quick
        self.app.run = lambda label, work, done: done(work())
        plan = quicksetup.Plan(port="1-9", choices=(("1-9", "2dc8:2031"),), actions=["Install KScreen"])
        with patch.object(quicksetup, "check", return_value=plan), \
                patch.object(quicksetup, "apply", return_value=quicksetup.Plan()) as apply:
            quick.retry.invoke()
            apply.assert_not_called()
            self.assertIn("Install KScreen", quick.report.get("1.0", "end"))
            quick.submit.invoke()
            apply.assert_called_once_with(plan)
            self.assertTrue(quick.submit.instate(["disabled"]))
            self.assertTrue(self.guide.marker.is_file())
            self.assertFalse(self.settings.exists())

    def test_compatibility_is_an_explicit_read_only_check(self):
        from src.button_buddy.gui import guide
        self.app.run = lambda label, work, done: done(work())
        with patch.object(guide, "command", return_value="Steam sleep hook yes") as doctor:
            self.guide.links["Check compatibility"].invoke()
            doctor.assert_called_once_with("doctor")
        self.assertIn("Steam sleep hook yes", self.guide.report.get("1.0", "end"))
        self.assertEqual(str(self.guide.report["state"]), "disabled")
        self.assertFalse(self.settings.exists())

    def test_first_launch_skip_and_reopen(self):
        guide = self.guide
        self.assertEqual(self.app.hub.select(), str(guide.pane))
        self.assertFalse(guide.marker.exists())
        with patch.object(self.app, "run") as calls:
            guide.next.invoke()
            guide.back.invoke()
            guide.skip.invoke()
            self.root.update()
            calls.assert_not_called()
        self.assertEqual(self.app.tabs.index("current"), 0)
        self.assertTrue(guide.marker.is_file())
        self.assertFalse(self.settings.exists())
        self.app.hub.select(guide.pane)
        self.assertEqual(guide.index, 0)
        self.assertTrue(guide.back.instate(["disabled"]))

    def test_navigation_preserves_progress_and_never_applies_actions(self):
        guide = self.guide
        with patch.object(self.app, "run") as calls:
            guide.links["Check dependencies"].invoke()
            self.assertEqual(calls.call_args.args[0], "Checking dependencies")
            self.app.toggle_dependencies()
            self.root.update()
            calls.reset_mock()
            guide.next.invoke()
            guide.links["Bluetooth"].invoke()
            self.root.update()
            self.assertEqual(self.app.tabs.index("current"), 1)
            self.app.hub.select(guide.pane)
            self.assertEqual(guide.index, 1)
            guide.next.invoke()
            guide.links["Shortcut wizard"].invoke()
            self.root.update()
            self.assertEqual(self.app.tabs.index("current"), 4)
            self.assertEqual(calls.call_args.args[0], "Checking Plasma shortcuts")
            self.app.hub.select(guide.pane)
            self.root.update()
            calls.reset_mock()
            guide.next.invoke()
            guide.links["After resume"].invoke()
            self.root.update()
            self.assertEqual(self.app.tabs.index("current"), 2)
            self.app.hub.select(guide.pane)
            self.assertEqual(guide.next.cget("text"), "Finish")
            guide.next.invoke()
            self.root.update()
            calls.assert_not_called()
            self.assertFalse(self.settings.exists())
            self.assertTrue(guide.marker.exists())

    def test_three_destinations_and_all_portraits(self):
        app = self.app
        self.assertEqual([app.hub.tab(t, "text") for t in app.hub.tabs()],
                         ["Home", "Customize", "Troubleshoot"])
        self.assertEqual(len(app.poses), 8)
        self.assertTrue(all(p.width() >= 73 and p.height() >= 73 for p in app.poses.values()))
        self.assertTrue(app.guide.quick.pane.winfo_ismapped())
        app.open_settings("Bluetooth")
        self.root.update()
        self.assertTrue(app.pages["Bluetooth"].winfo_ismapped())
        app.hub.select(app.help)
        self.root.update()
        self.assertTrue(app.health.winfo_ismapped())
