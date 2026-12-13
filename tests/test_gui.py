"""Exercise the real Tk widgets in CI using a virtual display."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class DisplaySettingsTests(unittest.TestCase):
    def test_display_choices(self):
        from src.button_buddy import config, gui

        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(config, "CONFIG", Path(tmp) / "config"), \
                patch.object(gui.App, "scan_usb"):
            config.CONFIG.write_text("WAKE_DISPLAY=1\nREFRESH_DISPLAY_MODE=1\n")
            root = gui.tk.Tk()
            self.addCleanup(root.destroy)
            app = gui.App(root, None)
            self.assertEqual(root.title(), "Button Buddy ’95")
            self.assertEqual((app.icon.width(), app.icon.height()), (500, 500))
            app.open_settings("After resume")
            root.update()
            self.assertEqual(gui.DISPLAY_ACTIONS[app.action.get()], ("1", "0", "1"))
            for name, flags in gui.DISPLAY_ACTIONS.items():
                app.action.set(name)
                app.action.event_generate("<<ComboboxSelected>>")
                root.update()
                self.assertEqual(tuple(app.values[k].get() for k in gui.DISPLAY_KEYS), flags)
                self.assertEqual(bool(app.refresh_panel.winfo_manager()), flags[1] == "1")
                self.assertEqual(bool(app.mode_panel.winfo_manager()), flags[2] == "1")
            with patch.object(app, "run") as run, patch.object(gui.messagebox, "askyesno") as confirm:
                confirm.return_value = False
                app.test_refresh()
                run.assert_not_called()
                confirm.return_value = True
                app.test_refresh()
                with patch.object(gui, "command") as command:
                    run.call_args.args[1]()
                    command.assert_called_once_with("display", "refresh", "--apply")
            self.assertEqual(config.CONFIG.read_text(), "WAKE_DISPLAY=1\nREFRESH_DISPLAY_MODE=1\n")
