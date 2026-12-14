"""Run the real preference and launcher paths in an isolated graphical login."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import cli, config, reconnect, session, shortcut, startup


class LoginTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        home = self.home = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="dad games ")))
        stack.enter_context(patch.dict(os.environ, HOME=str(home), WAYLAND_DISPLAY="wayland-test",
                                      XDG_DATA_HOME=str(home / "share"), XDG_DATA_DIRS=str(home / "other")))
        def mock(obj, key, *args, **kw):
            return stack.enter_context(patch.object(obj, key, *args, **kw))
        mock(startup.os, "geteuid", return_value=1000)
        mock(config, "CONFIG", home / "prefs/resume-display/config")
        mock(reconnect, "DIRECTORY", home / "prefs/systemd/user")
        mock(session, "STEAM_HOOK", home / "hook")
        mock(startup, "ROOT", Path("/usr/lib/8bitdo-linux"))
        self.desktop = mock(session, "active_desktop", return_value=True)
        mock(startup.shutil, "which", return_value="/usr/bin/tool")
        self.watcher = reconnect.DIRECTORY / reconnect.UNIT
        self.listener = Path("/usr/lib/systemd/user") / session.UNIT
        self.watcher.parent.mkdir(parents=True)
        self.watcher.write_text(reconnect.unit_text("2dc8:2031", "connect"))
        self.units = {
            name: dict(LoadState="loaded", ActiveState="active", UnitFileState="enabled",
                       FragmentPath=str(path)) for name, path in
            [(reconnect.UNIT, self.watcher), (session.UNIT, self.listener)]}
        mock(session, "unit_state", side_effect=lambda name: self.units[name].copy())
        self.manager = mock(reconnect, "manager", side_effect=self.manage)
        self.run = mock(subprocess, "run", side_effect=AssertionError("Unexpected external command"))
        self.resume = mock(session, "resume", side_effect=AssertionError("Unexpected resume"))
        config.save({"RESUME_DELAY": "11", "STEAM_CLIENT": "flatpak",
                     "REFRESH_DISPLAY_DPMS": "1", "OPEN_STEAM_BIG_PICTURE": "0"})

    def manage(self, action, *args):
        if action == "daemon-reload":
            for path in (self.watcher, self.listener):
                if self.units[path.name]["LoadState"] == "not-found" and path.exists():
                    self.units[path.name].update(LoadState="loaded", UnitFileState="disabled",
                                                 ActiveState="inactive", FragmentPath=str(path))
        elif action == "enable":
            self.units[args[0]]["UnitFileState"] = "enabled"
        elif action in ("start", "restart"):
            self.units[args[0]]["ActiveState"] = "active"

    def invoke(self, *args):
        with patch("sys.argv", ["button-buddy", *args]):
            return cli.main()

    def test_read_only_status_then_healthy_login_is_idle(self):
        self.assertEqual(self.invoke("startup", "status"), 0)
        self.assertFalse(startup.profile().exists())
        self.assertEqual(self.invoke("startup", "enable"), 0)
        self.assertEqual(startup.profile().stat().st_mode & 0o777, 0o600)
        self.assertIn('Exec="/usr/lib/8bitdo-linux/bin/8bitdo-linux" startup restore', startup.launcher().read_text())
        paths = (config.CONFIG, startup.profile(), self.watcher, startup.launcher())
        before = [p.stat().st_mtime_ns for p in paths]
        self.assertEqual(self.invoke("startup", "restore"), 0)
        self.assertEqual(before, [p.stat().st_mtime_ns for p in paths])
        self.manager.assert_not_called()

    def test_reset_preferences_and_lost_watcher_recover_without_controller(self):
        startup.enable()
        saved = config.load()
        config.CONFIG.write_text("# reset\nRESUME_DELAY=0\n")
        self.watcher.unlink()
        self.units[reconnect.UNIT] = dict(LoadState="not-found")
        self.units[session.UNIT].update(ActiveState="inactive", UnitFileState="disabled")
        startup.restore()
        self.assertEqual(config.load(), saved)
        self.assertEqual(self.watcher.read_text(), reconnect.unit_text("2dc8:2031", "connect"))
        backup, = config.CONFIG.parent.glob("config.before-login-*")
        self.assertEqual(backup.read_text(), "# reset\nRESUME_DELAY=0\n")
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.manager.assert_any_call("start", session.UNIT)
        self.manager.assert_any_call("enable", reconnect.UNIT)
        self.manager.reset_mock()
        startup.restore()
        self.manager.assert_not_called()

    def test_latest_save_and_deliberate_disables_win(self):
        startup.enable()
        self.assertEqual(self.invoke("config", "RESUME_DELAY=20"), 0)
        with patch.object(session, "service", return_value=0):
            self.assertEqual(self.invoke("disable"), 0)
        self.assertEqual(self.invoke("reconnect", "disable", "--apply"), 0)
        config.CONFIG.unlink()
        self.manager.reset_mock()
        startup.restore()
        self.assertEqual(config.load()["RESUME_DELAY"], "20")
        self.assertFalse(self.watcher.exists())
        self.assertFalse(startup.read_profile()["listener"])
        self.manager.assert_not_called()
        self.assertEqual(self.invoke("startup", "disable"), 0)
        self.assertFalse(startup.launcher().exists())
        self.assertRaises(ValueError, startup.restore)

    def test_invalid_profile_blocks_live_settings_services_and_shortcuts(self):
        startup.enable()
        startup.profile().write_text('{"invalid": true}\n')
        before = config.CONFIG.read_bytes()
        with patch.object(session, "service") as listener, \
                patch.object(reconnect, "control") as receiver, \
                patch.object(shortcut, "_install") as install, patch.object(shortcut, "_remove") as remove:
            service_args = cli.parser().parse_args(["disable"])
            receiver_args = cli.parser().parse_args(["reconnect", "disable", "--apply"])
            operations = [lambda: config.save({"RESUME_DELAY": "20"}),
                          lambda: service_args.handler(service_args),
                          lambda: receiver_args.handler(receiver_args), shortcut.install, shortcut.remove]
            for operation in operations:
                with self.assertRaisesRegex(ValueError, "Invalid login profile"):
                    operation()
            for operation in (listener, receiver, install, remove):
                operation.assert_not_called()
        self.assertEqual(config.CONFIG.read_bytes(), before)
        self.assertEqual(startup.profile().read_text(), '{"invalid": true}\n')

    def test_profile_write_is_prepared_before_changing_a_service(self):
        startup.enable()
        before = startup.profile().read_bytes()
        args = cli.parser().parse_args(["disable"])
        with patch.object(startup.tempfile, "NamedTemporaryFile", side_effect=OSError("disk full")), \
                patch.object(session, "service") as service:
            with self.assertRaisesRegex(OSError, "disk full"):
                args.handler(args)
        service.assert_not_called()
        self.assertEqual(startup.profile().read_bytes(), before)

    def test_failed_live_action_keeps_profile_and_cleans_staged_file(self):
        startup.enable()
        before = startup.profile().read_bytes()
        files = set(config.CONFIG.parent.iterdir())
        args = cli.parser().parse_args(["disable"])
        with patch.object(session, "service", side_effect=RuntimeError("service failure")):
            with self.assertRaisesRegex(RuntimeError, "service failure"):
                args.handler(args)
        self.assertEqual(startup.profile().read_bytes(), before)
        self.assertEqual(set(config.CONFIG.parent.iterdir()), files)

    def test_late_profile_commit_failure_reports_that_live_change_may_be_active(self):
        startup.enable()
        before = startup.profile().read_bytes()
        files = set(config.CONFIG.parent.iterdir())
        replace = os.replace

        def commit(source, target):
            if Path(target) == startup.profile():
                raise OSError("profile rename failed")
            return replace(source, target)

        with patch.object(startup.os, "replace", side_effect=commit):
            with self.assertRaisesRegex(RuntimeError, "may already be active.*disable login repair"):
                config.save({"RESUME_DELAY": "20"})
        self.assertEqual(config.load()["RESUME_DELAY"], "20")
        self.assertEqual(startup.profile().read_bytes(), before)
        self.assertEqual(set(config.CONFIG.parent.iterdir()), files)

    def test_tracking_updates_only_explicit_intent_and_respects_opt_out(self):
        startup.enable()
        saved = startup.read_profile()
        config.CONFIG.write_text(config.CONFIG.read_text() + "RESUME_DELAY=37\n")
        config.save({"START_STEAM": "1"})
        current = startup.read_profile()
        self.assertEqual(current["settings"], {**saved["settings"], "START_STEAM": "1"})
        self.assertEqual(config.load()["RESUME_DELAY"], "37")
        self.assertEqual(current["receiver"], saved["receiver"])
        startup.disable()
        disabled = startup.profile().read_bytes()
        config.save({"RESUME_DELAY": "23"})
        self.assertEqual(startup.profile().read_bytes(), disabled)
        self.assertFalse(startup.enabled())

    def test_older_profile_survives_an_added_setting_without_adopting_it(self):
        startup.enable()
        before = startup.profile().read_bytes()
        defaults = self.home / "new-defaults.conf"
        defaults.write_text(config.EXAMPLE.read_text() + "FUTURE_OPTION=0\n")
        with patch.dict(config.FIELDS, {"FUTURE_OPTION": "[01]"}), patch.object(config, "EXAMPLE", defaults):
            self.assertNotIn("FUTURE_OPTION", startup.read_profile()["settings"])
            self.assertEqual(startup.profile().read_bytes(), before)
            config.save({"FUTURE_OPTION": "1", "RESUME_DELAY": "0"}, track=False)
            startup.restore()
            self.assertEqual(config.load()["RESUME_DELAY"], "11")
            self.assertEqual(config.load()["FUTURE_OPTION"], "1")
            self.assertEqual(startup.profile().read_bytes(), before)
            stamp = config.CONFIG.stat().st_mtime_ns
            backups = set(config.CONFIG.parent.glob("config.before-login-*"))
            startup.restore()
            self.assertEqual(config.CONFIG.stat().st_mtime_ns, stamp)
            self.assertEqual(set(config.CONFIG.parent.glob("config.before-login-*")), backups)
            config.save({"START_STEAM": "1"})
            self.assertNotIn("FUTURE_OPTION", startup.read_profile()["settings"])
            config.save({"FUTURE_OPTION": "0"})
            self.assertEqual(startup.read_profile()["settings"]["FUTURE_OPTION"], "0")
        self.manager.assert_not_called()

    def test_unknown_schema_and_incomplete_original_settings_remain_rejected(self):
        startup.enable()
        original = startup.read_profile()
        missing = original["settings"].copy()
        missing.pop("RESUME_DELAY")
        for data in ({**original, "version": 3}, {**original, "version": True},
                     {**original, "settings": missing},
                     {**original, "settings": {**original["settings"], "UNKNOWN": "1"}}):
            with self.subTest(data=data):
                content = json.dumps(data)
                startup.profile().write_text(content)
                self.assertRaises(ValueError, startup.read_profile)
                self.assertEqual(startup.profile().read_text(), content)
        self.manager.assert_not_called()

    def test_saved_guide_trigger_survives_reset(self):
        startup.enable()
        with patch.object(reconnect, "check_guide"), \
                patch.object(reconnect.usb, "discover", return_value=[dict(port="1-11.2", id="2dc8:2031")]):
            self.assertEqual(self.invoke("reconnect", "enable", "--id", "2dc8:2031", "--apply"), 0)
        self.watcher.write_text(reconnect.unit_text("2dc8:2031", "connect"))
        startup.restore()
        self.assertEqual(self.watcher.read_text(), reconnect.unit_text("2dc8:2031", "xbox", "1-11.2"))

    def test_scoped_profile_recovers_exact_connection_without_connected_hardware(self):
        expected = reconnect.unit_text("2dc8:2031", "connect", "1-11.2")
        self.watcher.write_text(expected)
        startup.enable()
        saved = startup.read_profile()
        self.assertEqual(saved["version"], 2)
        self.assertEqual(saved["receiver"], ["2dc8:2031", "connect", "1-11.2"])
        self.watcher.unlink()
        self.units[reconnect.UNIT] = dict(LoadState="not-found")
        with patch.object(reconnect.usb, "discover", side_effect=AssertionError("No hardware required")):
            startup.restore()
        self.assertEqual(self.watcher.read_text(), expected)
        self.assertEqual(startup.read_profile(), saved)

    def test_profile_migrates_only_after_successful_explicit_receiver_change(self):
        startup.enable()
        saved = startup.profile().read_bytes()
        self.assertEqual(startup.read_profile()["version"], 1)
        with self.assertRaisesRegex(RuntimeError, "operation failed"):
            with startup.track_change(receiver=["2dc8:2031", "connect", "1-11.2"]):
                raise RuntimeError("operation failed")
        self.assertEqual(startup.profile().read_bytes(), saved)
        with startup.track_change(receiver=["2dc8:2031", "connect", "1-11.2"]):
            pass
        self.assertEqual(startup.read_profile()["version"], 2)
        self.assertEqual(startup.read_profile()["receiver"][2], "1-11.2")

    def test_login_cannot_broaden_or_retarget_an_existing_scoped_watcher(self):
        for saved_port in (None, "1-11.3"):
            with self.subTest(saved_port=saved_port):
                self.watcher.write_text(reconnect.unit_text("2dc8:2031", "connect", saved_port))
                startup.enable()
                current = reconnect.unit_text("2dc8:2031", "connect", "1-11.2")
                self.watcher.write_text(current)
                with self.assertRaisesRegex(RuntimeError, "Different controller watcher"):
                    startup.restore()
                self.assertEqual(self.watcher.read_text(), current)
        self.manager.assert_not_called()

    def test_scoped_profile_rejects_invalid_port_and_mismatched_versions(self):
        startup.enable()
        original = startup.read_profile()
        for version, receiver in ((1, ["2dc8:2031", "connect", "1-11.2"]),
                                  (2, ["2dc8:2031", "connect"]),
                                  (2, ["2dc8:2031", "connect", "1-11.2 --apply"]),
                                  (2, ["2dc8:2031", "connect", None])):
            with self.subTest(version=version, receiver=receiver):
                startup.profile().write_text(json.dumps({**original, "version": version, "receiver": receiver}))
                with self.assertRaises(ValueError):
                    startup.read_profile()
        self.manager.assert_not_called()

    def test_foreign_and_masked_units_untouched(self):
        startup.enable()
        self.units[session.UNIT]["DropInPaths"] = "local.conf"
        self.watcher.write_text(reconnect.MARKER + "edited locally")
        self.assertRaises(RuntimeError, startup.restore)
        self.assertTrue(self.watcher.read_text().endswith("edited locally"))
        self.watcher.unlink()
        self.watcher.symlink_to("/dev/null")
        self.units[reconnect.UNIT]["UnitFileState"] = "masked"
        self.assertRaises(RuntimeError, startup.restore)
        self.assertTrue(self.watcher.is_symlink())
        self.manager.assert_not_called()

    def test_missing_home_unit_uses_bundled_template(self):
        root = self.home / ".local/lib/8bitdo-linux"
        template = root / "systemd/user/resume-display.service.in"
        template.parent.mkdir(parents=True)
        template.write_text((config.ROOT / "systemd/user" / template.name).read_text())
        self.listener = reconnect.DIRECTORY / session.UNIT
        with patch.object(startup, "ROOT", root):
            startup.enable()
            self.units[session.UNIT] = dict(LoadState="not-found")
            startup.restore()
            self.assertIn('ExecStart="%h/.local/bin/8bitdo-linux" listen', self.listener.read_text())

    def test_skip_inactive_session_invalid_profile_and_changed_launcher(self):
        startup.enable()
        config.CONFIG.unlink()
        self.desktop.return_value = False
        self.assertRaises(ValueError, startup.restore)
        self.desktop.return_value = True
        data = startup.read_profile()
        data["receiver"][0] = "2dc8:2031\nExecStart=invalid"
        startup.profile().write_text(json.dumps(data))
        self.assertRaises(ValueError, startup.restore)
        startup.launcher().write_text("custom")
        self.assertRaises(ValueError, startup.disable)
        self.assertEqual(startup.launcher().read_text(), "custom")
        self.assertFalse(config.CONFIG.exists())
        self.manager.assert_not_called()

    def test_do_not_follow_config_link_or_restore_hdmi_mode_without_review(self):
        config.save({"REFRESH_DISPLAY_DPMS": "0", "REFRESH_DISPLAY_MODE": "1"}, accept_risk=True)
        startup.enable()
        config.CONFIG.unlink()
        config.CONFIG.symlink_to(config.EXAMPLE)
        self.assertRaisesRegex(RuntimeError, "regular file", startup.restore)
        config.CONFIG.unlink()
        with self.assertRaisesRegex(RuntimeError, "soundbar"):
            startup.restore()
        self.assertFalse(config.CONFIG.exists())
        self.manager.assert_not_called()

    def test_new_steam_hook_blocks_duplicate_activation(self):
        config.save({"OPEN_STEAM_BIG_PICTURE": "1"})
        startup.enable()
        session.STEAM_HOOK.touch(mode=0o700)
        self.units[session.UNIT]["ActiveState"] = "inactive"
        self.assertRaisesRegex(RuntimeError, "Steam sleep hook", startup.restore)
        self.manager.assert_not_called()
