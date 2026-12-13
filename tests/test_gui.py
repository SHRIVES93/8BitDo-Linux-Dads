"""Exercise the real Tk widgets in CI using a virtual display."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class DisplaySettingsTests(unittest.TestCase):
    def test_resume_controls_and_repair_route_preserve_unsaved_settings(self):
        from src.button_buddy import config, gui

        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "CONFIG", Path(tmp) / "config"):
            root = gui.tk.Tk()
            self.addCleanup(root.destroy)
            app = gui.App(root, None)
            app.run = lambda label, work, done: done(work())
            app.values["RESUME_DELAY"].set("23")
            with patch.object(gui.settings.session, "unit_state", return_value={
                    "LoadState": "loaded", "UnitFileState": "disabled", "ActiveState": "inactive"}), \
                    patch.object(gui.settings, "command") as command:
                app.repair("Service")
                root.update()
                self.assertEqual(app.tabs.tab("current", "text"), "After resume")
                app.check_resume_status()
                command.assert_not_called()
                app.resume_toggle.invoke()
                command.assert_called_once_with("enable")
            self.assertEqual(app.values["RESUME_DELAY"].get(), "23")
            self.assertFalse(config.CONFIG.exists())
            self.assertIn("Recovery", app.pages)
            self.assertNotIn("Service", app.pages)

    def test_desktop_save_rejects_stale_companion_settings(self):
        from src.button_buddy import config, gui

        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "CONFIG", Path(tmp) / "config"):
            root = gui.tk.Tk()
            self.addCleanup(root.destroy)
            app = gui.App(root, None)
            app.run = lambda label, work, done: done(work())
            config.save({"RESUME_DELAY": "17"})
            app.values["START_STEAM"].set("1")
            with self.assertRaises(config.SettingsConflict):
                app.save()
            self.assertEqual(config.load()["RESUME_DELAY"], "17")
            with patch.object(gui.messagebox, "askyesno", return_value=True):
                app.reload_settings()
            self.assertEqual(app.values["RESUME_DELAY"].get(), "17")
            app.values["START_STEAM"].set("1")
            app.save()
            self.assertEqual(config.load()["START_STEAM"], "1")
            self.assertEqual(config.load()["RESUME_DELAY"], "17")

    def test_login_actions_require_confirmation_and_reload_the_form(self):
        from src.button_buddy import config, gui

        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "CONFIG", Path(tmp) / "config"):
            root = gui.tk.Tk()
            self.addCleanup(root.destroy)
            app = gui.App(root, None)
            app.run = lambda label, work, done: done(work())
            with patch.object(gui.messagebox, "askyesno", return_value=False) as ask, \
                    patch.object(gui, "command", return_value="ok") as command:
                app.recovery_action("enable")
                app.recovery_action("restore")
                command.assert_not_called()
                ask.return_value = True
                app.recovery_action("enable")
                command.assert_called_with("startup", "enable")
                config.CONFIG.write_text("RESUME_DELAY=14\nREFRESH_DISPLAY_DPMS=1\n")
                app.recovery_action("restore")
                command.assert_called_with("startup", "restore")
                self.assertEqual(app.values["RESUME_DELAY"].get(), "14")
                self.assertEqual(gui.DISPLAY_ACTIONS[app.action.get()], ("0", "1", "0"))
                app.recovery_action("disable")
                command.assert_called_with("startup", "disable")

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
