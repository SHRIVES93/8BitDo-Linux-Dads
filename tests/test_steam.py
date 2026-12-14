"""Steam selection should respect a running client and opt-in settings."""
import unittest
from unittest.mock import patch

from src.button_buddy import steam


class SteamTests(unittest.TestCase):
    @patch.object(steam, "running_steam", return_value=None)
    def test_closed_client_stays_closed(self, _active):
        with patch.object(steam.shutil, "which") as which:
            self.assertIsNone(steam.steam_command({"STEAM_CLIENT": "auto", "START_STEAM": "0"}))
            which.assert_not_called()

    @patch.object(steam, "running_steam", return_value="flatpak")
    def test_active_flatpak_wins_over_native_launcher(self, _active):
        with patch.object(steam.shutil, "which", side_effect=lambda name: "/usr/bin/" + name), \
                patch.object(steam, "capture", return_value="installed"):
            settings = {"STEAM_CLIENT": "auto", "START_STEAM": "0"}
            self.assertEqual(steam.steam_command(settings), [
                "/usr/bin/flatpak", "run", "com.valvesoftware.Steam", "steam://open/bigpicture"])
            settings["STEAM_CLIENT"] = "native"
            with self.assertRaisesRegex(RuntimeError, "STEAM_CLIENT"):
                steam.steam_command(settings)

class CouchPlayTests(unittest.TestCase):
    def test_explicit_launch_does_not_change_resume(self):
        from src.button_buddy import cli, config
        prefs = {"START_STEAM": "0", "STEAM_CLIENT": "flatpak"}
        with patch.object(config, "load", return_value=prefs), patch.object(steam, "big_picture") as launch:
            args = cli.parser().parse_args(["play"])
            args.handler(args)
            launch.assert_called_once_with(dict(prefs, START_STEAM="1"))
            self.assertEqual(prefs["START_STEAM"], "0")

    def test_suspend_requires_explicit_confirmation(self):
        from src.button_buddy import gui
        from unittest.mock import Mock
        app = Mock(busy=False)
        with patch.object(gui.messagebox, "askyesno", return_value=False) as ask:
            self.assertFalse(gui.App.try_suspend(app))
            app.run.assert_not_called()
            self.assertEqual(ask.call_args.kwargs["default"], "no")
            ask.return_value = True
            self.assertTrue(gui.App.try_suspend(app))
            with patch.object(gui.subprocess, "run") as run:
                app.run.call_args.args[1]()
                self.assertEqual(run.call_args.args[0], ["systemctl", "suspend"])

    def test_busy_tests_do_not_open_a_confirmation_or_start_commands(self):
        from src.button_buddy import gui
        from unittest.mock import Mock
        app = Mock(busy=True)
        with patch.object(gui.messagebox, "askyesno") as ask:
            self.assertFalse(gui.App.try_suspend(app))
            self.assertFalse(gui.App.test_refresh(app))
            ask.assert_not_called()
            app.run.assert_not_called()

    def test_display_request_returns_only_whether_the_user_started_it(self):
        from src.button_buddy import gui
        from unittest.mock import Mock
        app = Mock(busy=False)
        with patch.object(gui.messagebox, "askyesno", return_value=False) as ask:
            self.assertFalse(gui.App.test_refresh(app))
            app.run.assert_not_called()
            self.assertEqual(ask.call_args.kwargs["default"], "no")
            ask.return_value = True
            self.assertTrue(gui.App.test_refresh(app))
            with patch.object(gui, "command") as command:
                app.run.call_args.args[1]()
                command.assert_called_once_with("display", "refresh", "--apply")
