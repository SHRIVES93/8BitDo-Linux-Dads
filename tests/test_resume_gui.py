"""Resume controls keep live service actions separate from unsaved preferences."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch


class ResumeCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import settings
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.settings = settings
        self.view = settings.ResumePage.__new__(settings.ResumePage)
        for name in ("root", "resume_enabled", "resume_toggle", "resume_state", "notice", "run"):
            setattr(self.view, name, Mock())
        self.view.busy = False
        self.view.listener_at_login = False
        self.view.resume_enabled.get.return_value = False
        self.view.resume_enabled.set.side_effect = lambda value: setattr(
            self.view.resume_enabled.get, "return_value", value)
        self.view.run.side_effect = lambda label, work, done: done(work())
        self.stopped = {"LoadState": "loaded", "UnitFileState": "disabled", "ActiveState": "inactive"}
        self.running = {"LoadState": "loaded", "UnitFileState": "enabled", "ActiveState": "active"}

    def test_check_is_read_only_and_enable_reports_actual_service_state(self):
        with patch.object(self.settings.session, "unit_state", return_value=self.stopped) as state, \
                patch.object(self.settings, "command") as command:
            self.view.check_resume_status()
            command.assert_not_called()
            self.assertFalse(self.view.resume_enabled.get())
            self.view.resume_enabled.set(True)
            state.return_value = self.running
            self.view.change_resume_enabled()
            command.assert_called_once_with("enable")
            self.assertTrue(self.view.resume_enabled.get())
            self.assertIn("running now", self.view.resume_state.configure.call_args.kwargs["text"])

    def test_failed_enable_restores_toggle_from_system_state(self):
        self.view.resume_enabled.set(True)
        with patch.object(self.settings.session, "unit_state", return_value=self.stopped), \
                patch.object(self.settings, "command", side_effect=RuntimeError("Cannot start listener")), \
                patch.object(self.settings.messagebox, "showerror") as error:
            self.view.change_resume_enabled()
        self.assertFalse(self.view.resume_enabled.get())
        self.view.resume_toggle.state.assert_called_with(["!disabled"])
        error.assert_called_once()

    def test_busy_toggle_does_not_queue_a_change(self):
        self.view.busy = True
        self.view.resume_enabled.set(True)
        self.view.change_resume_enabled()
        self.assertFalse(self.view.resume_enabled.get())
        self.view.run.assert_not_called()

    def test_unknown_status_is_not_presented_as_a_disabled_service(self):
        self.view.show_resume_status({})
        self.view.resume_toggle.state.assert_called_with(["disabled"])
        self.assertIn("unavailable", self.view.resume_state.configure.call_args.kwargs["text"])

    def test_test_keeps_display_confirmation_and_never_saves_preferences(self):
        saved = {"REFRESH_DISPLAY_DPMS": "1", "REFRESH_DISPLAY_MODE": "0"}
        with patch.object(self.settings.config, "load", return_value=saved), \
                patch.object(self.settings.config, "save") as save, \
                patch.object(self.settings.messagebox, "askyesno", return_value=False) as confirm, \
                patch.object(self.settings.session, "resume") as resume:
            self.view.test_resume_actions()
            resume.assert_not_called()
            self.assertEqual(confirm.call_args.kwargs["default"], "no")
            confirm.return_value = True
            self.view.test_resume_actions()
            resume.assert_called_once_with(settings=saved)
            save.assert_not_called()

    def test_second_writer_during_confirmation_cannot_change_the_reviewed_actions(self):
        config = self.settings.config
        session = self.settings.session
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(config, "CONFIG", Path(directory) / "prefs/resume-display/config"):
            config.save({"OPEN_STEAM_BIG_PICTURE": "0", "WAKE_DISPLAY": "0",
                         "REFRESH_DISPLAY_DPMS": "1", "REFRESH_DISPLAY_MODE": "0"}, track=False)
            reviewed = config.load()

            def confirm(*args, **kwargs):
                # Another desktop changes its saved action while this prompt is open.
                config.save({"REFRESH_DISPLAY_DPMS": "0", "REFRESH_DISPLAY_MODE": "1"},
                            accept_risk=True, track=False)
                return True

            with patch.object(self.settings.messagebox, "askyesno", side_effect=confirm) as prompt, \
                    patch.object(session, "refresh") as refresh, patch.object(session, "big_picture") as steam, \
                    patch.object(self.settings, "command", side_effect=lambda *args: session.resume()) as command:
                self.view.test_resume_actions()
            prompt.assert_called_once()
            self.assertEqual(prompt.call_args.args[0], "Refresh all screens now?")
            refresh.assert_called_once_with(reviewed)
            steam.assert_not_called()
            command.assert_not_called()
            self.assertEqual(config.load()["REFRESH_DISPLAY_MODE"], "1")
            self.assertEqual(config.load()["REFRESH_DISPLAY_DPMS"], "0")
