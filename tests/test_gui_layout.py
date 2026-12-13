"""Primary settings and prerequisite actions must remain reachable at small sizes."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class LayoutTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        settings = patch.object(config, "CONFIG", Path(home.name) / "config")
        settings.start()
        self.addCleanup(settings.stop)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = gui.App(self.root, None)
        self.root.update()

    def buttons(self, parent):
        found = {}
        for widget in parent.winfo_children():
            if widget.winfo_class() == "TButton":
                found[widget.cget("text")] = widget
            found.update(self.buttons(widget))
        return found

    def assert_reachable(self, page, labels):
        buttons = self.buttons(page)
        for label in labels:
            with self.subTest(action=label):
                button = buttons[label]
                button.focus_force()
                self.root.update()
                self.assertTrue(button.winfo_ismapped())
                viewport = page.canvas
                x = button.winfo_rootx() - viewport.winfo_rootx()
                y = button.winfo_rooty() - viewport.winfo_rooty()
                self.assertGreaterEqual(x, 0)
                self.assertGreaterEqual(y, 0)
                self.assertLessEqual(x + button.winfo_width(), viewport.winfo_width())
                self.assertLessEqual(y + button.winfo_height(), viewport.winfo_height())

    def test_required_and_optional_system_actions_fit_or_scroll_into_view(self):
        app = self.app
        app.hub.select(app.help)
        app.help_tabs.select(app.setup.pane)
        for width, height in ((900, 690), (760, 610)):
            with self.subTest(size=(width, height)):
                self.root.geometry(f"{width}x{height}")
                self.root.update()
                self.assert_reachable(app.setup.pane, (
                    "Check again", "Install missing packages", "Copy terminal command",
                    "Check Decky", "Decky install / recovery", "Button Buddy plugin guide"))

    def test_resume_actions_and_save_remain_reachable_with_full_display_options(self):
        app = self.app
        app.open_settings("After resume")
        app.action.set("Temporarily switch resolution or refresh rate")
        app.display_options()
        for width, height in ((900, 690), (760, 610)):
            with self.subTest(size=(width, height)):
                self.root.geometry(f"{width}x{height}")
                self.root.update()
                self.assert_reachable(app.pages["After resume"], (
                    "Check status", "Test resume actions", "Find displays", "Save settings", "Reload settings"))

    def test_controller_and_recovery_actions_remain_reachable(self):
        for title, labels in (("USB & receiver", ("Apply trigger", "Turn off controller refresh")),
                              ("Recovery", ("Save setup for login", "Repair now", "Turn off login repair"))):
            self.app.open_settings(title)
            self.root.geometry("760x610")
            self.root.update()
            self.assert_reachable(self.app.pages[title], labels)
