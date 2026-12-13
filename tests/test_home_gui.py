"""Home keeps one setup plan and routes manual work without writing preferences."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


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
