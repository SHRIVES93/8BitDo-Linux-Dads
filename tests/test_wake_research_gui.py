"""The optional wake research window copies text and creates only manual drafts."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class WakeResearchGuiTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui
        from src.button_buddy.gui import wake_research

        self.module = wake_research
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.patch = patch.object(config, "CONFIG", self.directory / "config")
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = gui.App(self.root, None)

    def test_copy_and_draft_need_no_controller_and_preserve_unsaved_preferences(self):
        self.app.values["RESUME_DELAY"].set("23")
        with patch.object(self.app, "run") as run, patch.object(self.module.webbrowser, "open") as browser:
            self.app.open_wake_research()
            panel = self.app.wake_research_window
            self.root.update()
            self.app.open_wake_research()
            self.assertIs(panel, self.app.wake_research_window)
            panel.copy_button.invoke()
            self.assertEqual(self.root.clipboard_get(), panel.data["prompt"])
            path = self.directory / "system-report.json"
            with patch.object(self.module.filedialog, "asksaveasfilename", return_value=str(path)):
                panel.report_button.invoke()
            self.assertEqual(json.loads(path.read_text()), panel.data["report"])
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with patch.object(self.module.filedialog, "asksaveasfilename", return_value=str(path)), \
                    patch.object(self.module.messagebox, "showerror") as error:
                panel.report_button.invoke()
            error.assert_called_once()
            self.assertEqual(json.loads(path.read_text()), panel.data["report"])
            self.assertEqual(self.app.values["RESUME_DELAY"].get(), "23")
            self.assertFalse((self.directory / "config").exists())
            run.assert_not_called()
            browser.assert_not_called()

    def test_cancel_and_clipboard_failure_leave_the_prompt_available(self):
        self.app.open_wake_research()
        panel = self.app.wake_research_window
        self.root.update()
        with patch.object(self.module.filedialog, "asksaveasfilename", return_value=""), \
                patch.object(self.module.system_report, "write_draft") as write:
            panel.new_report()
        write.assert_not_called()
        with patch.object(panel.window, "clipboard_append", side_effect=self.module.tk.TclError):
            panel.copy_prompt()
        self.assertIn("copy it manually", panel.status.cget("text"))
        self.assertEqual(panel.prompt.get("1.0", "end-1c"), panel.data["prompt"])
        self.assertEqual(panel.prompt.cget("state"), "disabled")

    def test_large_zoom_window_keeps_research_and_report_controls_in_viewport(self):
        self.app.zoom.set_percent(200)
        self.app.open_wake_research()
        panel = self.app.wake_research_window
        self.root.update()
        self.assertTrue(panel.copy_button.winfo_exists())
        self.assertTrue(panel.report_button.winfo_exists())
        self.assertLessEqual(panel.window.winfo_width(), panel.window.winfo_screenwidth())
        self.assertLessEqual(panel.window.winfo_height(), panel.window.winfo_screenheight())
        for control in (panel.copy_button, panel.report_button):
            control.focus_force()
            self.root.update()
            viewport = panel.viewport.canvas
            x = control.winfo_rootx() - viewport.winfo_rootx()
            y = control.winfo_rooty() - viewport.winfo_rooty()
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x + control.winfo_width(), viewport.winfo_width())
            self.assertLessEqual(y + control.winfo_height(), viewport.winfo_height())


if __name__ == "__main__":
    unittest.main()
