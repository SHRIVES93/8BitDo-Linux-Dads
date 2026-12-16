"""Explicit resume tests use reviewed settings; automatic resume keeps live reads."""
import os
import subprocess
import unittest
from unittest.mock import call, patch

from src.button_buddy import config, session


class ResumeSnapshotTests(unittest.TestCase):
    def setUp(self):
        # Read only the checked-in defaults, never the account's live config.
        self.settings = config._read(config.EXAMPLE)

    def test_explicit_snapshot_is_copied_without_reloading_or_saving(self):
        supplied = {**self.settings, "OPEN_STEAM_BIG_PICTURE": "1"}
        reviewed = supplied.copy()

        def refresh(values):
            self.assertIsNot(values, supplied)
            supplied["OPEN_STEAM_BIG_PICTURE"] = "0"

        with patch.object(config, "load") as load, patch.object(config, "save") as save, \
                patch.object(session, "refresh", side_effect=refresh), patch.object(session, "big_picture") as steam:
            self.assertEqual(session.resume(settings=supplied), 0)
        steam.assert_called_once_with(reviewed)
        load.assert_not_called()
        save.assert_not_called()

    def test_incomplete_or_invalid_snapshot_cannot_run_any_action(self):
        missing = self.settings.copy()
        missing.pop("OPEN_STEAM_BIG_PICTURE")
        for values in ([], missing, {**self.settings, "UNKNOWN": "1"},
                       {**self.settings, "RESUME_DELAY": "99"},
                       {**self.settings, "START_STEAM": True}):
            with self.subTest(values=values), patch.object(session, "refresh") as refresh, \
                    patch.object(session, "big_picture") as steam:
                self.assertRaises(ValueError, session.resume, settings=values)
                refresh.assert_not_called()
                steam.assert_not_called()

    def test_automatic_resume_reloads_and_retains_delay_and_session_gate(self):
        first = {**self.settings, "RESUME_DELAY": "3", "OPEN_STEAM_BIG_PICTURE": "0"}
        second = {**first, "RESUME_DELAY": "7"}
        with patch.dict(os.environ, WAYLAND_DISPLAY="wayland-test"), \
                patch.object(config, "load", side_effect=[first, second]) as load, \
                patch.object(session.time, "sleep") as sleep, patch.object(session, "update_environment") as update, \
                patch.object(session, "active_desktop", side_effect=[False, True]), \
                patch.object(session, "refresh") as refresh, patch.object(session, "big_picture") as steam:
            self.assertEqual(session.resume(automatic=True), 0)
            self.assertEqual(session.resume(automatic=True), 0)
        self.assertEqual(load.call_count, 2)
        self.assertEqual(sleep.call_args_list, [call(3), call(7)])
        self.assertEqual(update.call_count, 2)
        refresh.assert_called_once_with(second)
        steam.assert_not_called()


class SharedSessionPolicy(unittest.TestCase):
    def test_automatic_controller_refresh_stays_dpms_only(self):
        with patch.object(subprocess, "run") as run:
            session.controller_refresh()
        run.assert_called_once_with([str(session.ROOT / "bin/8bitdo-linux"), "display", "refresh", "--apply"],
                                    check=True, timeout=30, stdin=subprocess.DEVNULL)

    def test_automatic_action_rejects_two_graphical_logins(self):
        settings = {**config._read(config.EXAMPLE), "RESUME_DELAY": "0"}
        def capture(*args):
            if args[1] == "list-sessions":
                return "1 1000 player seat0 tty2\n2 1000 player seat0 tty3"
            values = {"Active": "yes", "Remote": "no", "Type": "wayland", "Desktop": "plasma"}
            selected = {option.removeprefix("--property=") for option in args[3:]}
            return "\n".join(f"{key}={value}" for key, value in values.items()
                             if key in selected or (not selected and value != ""))
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0", "XDG_CURRENT_DESKTOP": "KDE"}), \
                patch.object(session.os, "getuid", return_value=1000), \
                patch.object(session, "capture", side_effect=capture), \
                patch.object(session, "update_environment"), patch.object(session.time, "sleep"), \
                patch.object(session, "refresh") as refresh, patch.object(session, "big_picture") as steam:
            self.assertFalse(session.active_desktop())
            self.assertIn("More than one local desktop", session.desktop_problem())
            self.assertEqual(session.resume(automatic=True, settings=settings), 0)
        refresh.assert_not_called()
        steam.assert_not_called()


if __name__ == "__main__":
    unittest.main()
