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
