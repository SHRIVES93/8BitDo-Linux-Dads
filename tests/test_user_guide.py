"""Help must stay available during setup without triggering the actions it explains."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class UserGuideTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.path = Path(home.name) / "config"
        settings = patch.object(config, "CONFIG", self.path)
        settings.start()
        self.addCleanup(settings.stop)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = gui.App(self.root, None)
        self.root.update()

    def test_f1_opens_one_contextual_window_even_during_setup(self):
        app = self.app
        app.open_settings("After resume")
        self.root.update()
        app.values["RESUME_DELAY"].set("13")
        app.busy = True
        with patch.object(app, "run") as run:
            self.root.focus_force()
            self.root.update()
            self.root.event_generate("<F1>")
            self.root.update()
            guide = app.user_guide
            self.assertEqual(guide.topic, "After resume")
            app.guide_btn.invoke()
            self.assertIs(app.user_guide, guide)
            guide.show("Recovery")
            self.assertIn("Save setup for login", guide.text.get("1.0", "end"))
            guide.jump.invoke()
            self.assertTrue(guide.window.winfo_exists())
            self.assertEqual(app.tabs.tab("current", "text"), "After resume")
            self.assertEqual(app.values["RESUME_DELAY"].get(), "13")
            run.assert_not_called()
            self.assertFalse(self.path.exists())
            guide.menu.focus_force()
            self.root.update()
            guide.menu.event_generate("<Escape>")
            self.root.update()
            self.assertFalse(guide.window.winfo_exists())

    def test_every_topic_links_to_its_screen_and_back(self):
        from src.button_buddy.gui.user_guide import TOPICS

        app = self.app
        with patch.object(app, "run") as run, patch.object(app, "recovery_action") as recovery, \
                patch.object(app.shortcut_wizard, "check"), patch.object(app.setup, "check"):
            self.assertEqual(set(TOPICS), {"Home", "Troubleshoot", "System checks", *app.pages})
            for topic in ("System checks", "Home", *app.pages, "System checks", "Troubleshoot"):
                app.guide_btn.invoke()
                guide = app.user_guide
                self.root.update()
                x, y, width, height = guide.menu.bbox(tuple(TOPICS).index(topic))
                for action in ("<ButtonPress-1>", "<ButtonRelease-1>"):
                    guide.menu.event_generate(action, x=x + width // 2, y=y + height // 2)
                self.root.update()
                self.assertEqual(guide.topic, topic)
                self.assertEqual(guide.text.cget("state"), "disabled")
                if topic == "Home":
                    self.assertIn("RDP", guide.text.get("1.0", "end"))
                    self.assertIn("SSH", guide.text.get("1.0", "end"))
                guide.jump.invoke()
                self.root.update()
                self.assertFalse(guide.window.winfo_exists())
                self.assertEqual(app.setup.pane.winfo_ismapped(), topic == "System checks")
                if topic == "Home":
                    self.assertTrue(app.controllers.pane.winfo_ismapped())
                    self.assertEqual(app.controllers.phase, "catalog")
                app.show_guide()
                self.assertEqual(app.user_guide.topic, topic)
            self.assertTrue(all(call.args == ("status",) for call in recovery.call_args_list))
            run.assert_not_called()
            self.assertFalse(self.path.exists())
