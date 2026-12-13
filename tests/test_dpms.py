"""Exercise the public CLI and resume path without a desktop or user settings."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from src.button_buddy import cli, config, display, session, steam


OFF = ["kscreen-doctor", "--dpms", "off"]
ON = ["kscreen-doctor", "--dpms", "on"]
OK = subprocess.CompletedProcess([], 0, "", "")
FAILED = subprocess.CompletedProcess([], 1, "", "KScreen unavailable")


class DisplayRefreshTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        enter = stack.enter_context
        home = enter(tempfile.TemporaryDirectory())
        enter(patch.dict(os.environ, HOME=home, XDG_RUNTIME_DIR=home, WAYLAND_DISPLAY="wayland-0"))
        enter(patch.object(config, "CONFIG", Path(home) / "config"))
        self.out = enter(redirect_stdout(StringIO()))
        self.err = enter(redirect_stderr(StringIO()))
        self.events = Mock()
        enter(patch("subprocess.run", self.events.run))
        enter(patch("time.sleep", self.events.sleep))
        self.events.run.return_value = OK

    def invoke(self, *args):
        with patch("sys.argv", ["8bitdo-linux", *args]):
            return cli.main()

    def commands(self):
        return [args[0] for args, _ in self.events.run.call_args_list]

    def assert_refresh_sequence(self):
        # Ignore process I/O options, but require the exact commands and delay in order.
        actions = [(name, args) for name, args, _ in self.events.mock_calls]
        self.assertEqual(actions, [("run", (OFF,)), ("sleep", (2,)), ("run", (ON,))])

    def test_preview_does_nothing(self):
        self.assertEqual(self.invoke("display", "refresh"), 0)
        self.assertIn("--apply", self.out.getvalue())
        self.assertEqual(self.events.mock_calls, [])

    def test_apply_matches_reference_script(self):
        self.assertEqual(self.invoke("display", "refresh", "--apply"), 0)
        self.assert_refresh_sequence()

    def test_apply_requires_wayland(self):
        del os.environ["WAYLAND_DISPLAY"]
        self.assertEqual(self.invoke("display", "refresh", "--apply"), 1)
        self.assertEqual(self.events.mock_calls, [])

    def test_off_failure_still_requests_on(self):
        self.events.run.side_effect = [FAILED, OK]
        self.assertEqual(self.invoke("display", "refresh", "--apply"), 1)
        self.assertEqual(self.commands(), [OFF, ON])

    def test_busy_display_is_left_alone(self):
        with display._display_lock():
            self.assertEqual(self.invoke("display", "refresh", "--apply"), 1)
        self.assertEqual(self.events.mock_calls, [])

    def test_existing_wake_only_action(self):
        config.CONFIG.write_text("OPEN_STEAM_BIG_PICTURE=0\nWAKE_DISPLAY=1\n")
        self.assertEqual(self.invoke("resume"), 0)
        self.assertEqual(self.commands(), [ON])

    def test_interruption_during_delay_still_requests_on(self):
        self.events.sleep.side_effect = KeyboardInterrupt
        self.assertEqual(self.invoke("display", "refresh", "--apply"), 130)
        self.assert_refresh_sequence()

    def test_retry_restores_power(self):
        self.events.run.side_effect = [OK, FAILED, OK]
        self.assertEqual(self.invoke("display", "refresh", "--apply"), 0)
        self.assertEqual(self.commands(), [OFF, ON, ON])

    def test_persistent_failure_suggests_recovery(self):
        self.events.run.side_effect = [OK, FAILED, FAILED]
        self.assertEqual(self.invoke("display", "refresh", "--apply"), 1)
        self.assertRegex(self.err.getvalue(), "kscreen-doctor --dpms on|8bitdo-linux display wake")
        self.assertEqual(self.commands(), [OFF, ON, ON])

    def test_existing_config_requires_opt_in_on_resume(self):
        config.CONFIG.write_text("OPEN_STEAM_BIG_PICTURE=0\nWAKE_DISPLAY=0\n")
        self.assertEqual(config.load()["REFRESH_DISPLAY_DPMS"], "0")
        self.assertEqual(self.invoke("resume"), 0)
        self.assertEqual(self.events.mock_calls, [])
        self.assertEqual(self.invoke("config", "REFRESH_DISPLAY_DPMS=1"), 0)
        self.assertEqual(self.invoke("resume"), 0)
        self.assert_refresh_sequence()

    def test_conflicts_rejected_on_load_and_incremental_save(self):
        for key in ("WAKE_DISPLAY", "REFRESH_DISPLAY_MODE"):
            with self.subTest(key=key):
                original = f"{key}=1\n"
                config.CONFIG.write_text(original)
                with self.assertRaises(ValueError):
                    config.save({"REFRESH_DISPLAY_DPMS": "1"})
                self.assertEqual(config.CONFIG.read_text(), original)
                config.CONFIG.write_text(original + "REFRESH_DISPLAY_DPMS=1\n")
                with self.assertRaises(ValueError):
                    config.load()

    def test_automatic_native_steam_does_not_refresh_by_default(self):
        config.CONFIG.write_text("START_STEAM=1\nSTEAM_CLIENT=native\n")
        with patch.object(session, "active_desktop", return_value=True), \
                patch.object(session, "update_environment"), \
                patch.object(steam, "running_steam", return_value=None), \
                patch("shutil.which", return_value="/usr/bin/steam"):
            self.assertEqual(session.resume(automatic=True), 0)
        self.events.sleep.assert_called_once_with(5)
        self.assertEqual(self.commands(), [[
            "systemd-run", "--user", "--quiet", "--collect", "--property=Type=exec",
            "--", "/usr/bin/steam", "steam://open/bigpicture",
        ]])

    def test_legacy_hook_warning_does_not_modify_hook(self):
        hook = config.CONFIG.parent / "steam-bigpicture"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o700)
        with patch.object(session, "STEAM_HOOK", hook):
            self.assertEqual(self.invoke("status"), 0)
            self.assertIn("OPEN_STEAM_BIG_PICTURE=0", self.err.getvalue())
            self.err.seek(0)
            self.err.truncate()
            config.save({"OPEN_STEAM_BIG_PICTURE": "0"})
            self.assertEqual(self.invoke("status"), 0)
            self.assertEqual(self.err.getvalue(), "")
        self.assertEqual(hook.read_text(), "#!/bin/sh\nexit 1\n")
        self.assertTrue(all(argv[0] == "systemctl" for argv in self.commands()))
