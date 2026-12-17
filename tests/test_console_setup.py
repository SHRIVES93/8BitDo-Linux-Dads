"""Exercise the real browser boundary against a disposable simulated Plasma session."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from src.button_buddy import browser_api as web, config, console_setup as console, session


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, HOME=str(self.home), WAYLAND_DISPLAY="wayland-0",
                                     KDE_SESSION_VERSION="6", XDG_CURRENT_DESKTOP="KDE"))
        stack.enter_context(patch.object(config, "CONFIG", self.home / "settings/config"))
        stack.enter_context(patch.object(os, "getuid", return_value=1000))
        stack.enter_context(patch.object(os, "geteuid", return_value=1000))
        self.desktop = stack.enter_context(patch.object(session, "desktop_problem", return_value=None))
        self.which = stack.enter_context(patch.object(console.shutil, "which", side_effect=lambda n: "/usr/bin/" + n))
        stack.enter_context(patch.object(console.console_steam, "inspect",
                                         return_value={"state": "unavailable", "detail": "No Steam"}))
        self.calls = stack.enter_context(patch.object(console.subprocess, "run", side_effect=self.run_command))
        self.manager = "plasmalogin.service"
        self.modules = "kcm_sddm   - SDDM\nkcm_plasmalogin  - Login Screen"
        self.cursor = "(true,)"
        self.values = {}
        self.defaults = {}
        self.writes = []
        self.failed = set()
        self.launched = []

    def run_command(self, argv, **kwargs):
        result = ""
        if argv[0] in ("kreadconfig6", "kwriteconfig6"):
            file, group, key = argv[2], argv[4], argv[6]
            local = Path(file).is_absolute()
            if local:
                self.assertEqual(Path(file).parent, self.home)
            if argv[0] == "kreadconfig6":
                fallback = argv[8] if local else self.defaults.get(key, argv[8])
                result = self.values.get(key, fallback)
            else:
                self.assertTrue(kwargs["check"])
                self.assertEqual(local, argv[7] == "--delete")
                self.writes.append((file, group, key, argv[7]))
                if (key, argv[7]) in self.failed:
                    raise subprocess.CalledProcessError(2, argv)
                if argv[7] == "--delete":
                    self.values.pop(key, None)
                else:
                    self.values[key] = argv[7]
        elif argv[0] == "systemctl":
            result = self.manager
        elif argv[0] == "/usr/bin/systemsettings" and argv[1:] == ("--list",):
            result = self.modules
        elif argv[0] == "systemd-run":
            self.launched.append(argv)
        elif argv[0] == "gdbus":
            self.assertEqual(argv[-2:], ("org.kde.kwin.Effects.isEffectSupported", "hidecursor"))
            result = self.cursor
        else:
            self.fail(f"Unexpected command: {argv}")
        return subprocess.CompletedProcess(argv, 0, result + "\n", "")

    def request(self, action="console_check", **params):
        if action == "console_apply":
            params.setdefault("operation_id", str(uuid4()))
        return web.respond({"api_version": 1, "action": action, "parameters": params})

    def options(self):
        response = self.request()
        self.assertTrue(response["ok"], response)
        return {option["id"]: option for option in response["result"]["options"]}

    def change(self, feature, *, undo=False, **params):
        options = self.options()
        self.assertEqual(options[feature]["state"], "managed" if undo else
                         "manual" if feature == "login" else "available")
        args = dict(feature=feature, undo=undo, confirm=True, review=options[feature]["review"])
        if not undo and feature in ("lock", "login"):
            args["accept_risk"] = True
        result = self.request("console_apply", **{**args, **params})
        self.assertTrue(result["ok"], result)
        return result["result"]["message"]

    def test_review_is_read_only_and_excludes_private_state(self):
        options = self.options()
        self.assertEqual(list(options), ["steam", "cursor", "lock", "login"])
        for option in options.values():
            self.assertEqual(set(option), {"id", "state", "detail", "review"})
        self.assertFalse(self.writes or self.launched or config.CONFIG.parent.exists())
        self.assertEqual(self.request(command="unsafe")["error"]["code"], "invalid_request")

    def test_confirmation_cannot_be_bundled_or_reused_for_access(self):
        options = self.options()
        for feature in ("lock", "login"):
            args = dict(feature=feature, confirm=True, review=options[feature]["review"], undo=False)
            for invalid in ({}, {"accept_risk": 1}, {"accept_risk": "true"}, {"accept_risk": False},
                            {"accept_risk": True, "confirm": False}):
                reply = self.request("console_apply", **{**args, **invalid})
                self.assertEqual(reply["error"]["code"], "confirmation_required")
            for invalid in ({"undo": 0}, {"feature": ["lock", "login"]}, {"user": "test"}, {"file": "x"}):
                reply = self.request("console_apply", **{**args, **invalid}, accept_risk=True)
                self.assertEqual(reply["error"]["code"], "invalid_request")
            reply = self.request("console_apply", **{**args, "review": options["cursor"]["review"]}, accept_risk=True)
            self.assertEqual(reply["error"]["code"], "review_changed")
            reply = self.request("console_apply", **{**args, "undo": True})
            self.assertFalse(reply["ok"])
        self.assertFalse(self.writes or self.launched)

    def test_lock_changes_only_automatic_keys_and_undo_restores_inheritance(self):
        self.values = {"LockOnStart": "true", "LockOnResume": "false", "Lock": "true",
                       "RequirePassword": "true", "Timeout": "15"}
        before = dict(self.values)
        self.change("lock")
        self.assertEqual(self.writes, [("kscreenlockerrc", "Daemon", key, "false")
                                      for key in ("Autolock", "LockOnStart")])
        self.assertEqual(self.values, {**before, "LockOnStart": "false", "Autolock": "false"})
        self.assertEqual(console._record("lock").stat().st_mode & 0o777, 0o600)
        self.change("lock", undo=True)
        self.assertEqual(self.values, before)
        self.assertFalse(console._record("lock").exists())

    def test_cursor_does_not_change_typing_or_clobber_later_edits(self):
        self.values = {"HideOnTyping": "false", "InactivityDuration": "20"}
        self.change("cursor")
        self.assertEqual(self.writes, [("kwinrc", "Effect-hidecursor", "InactivityDuration", "5"),
                                      ("kwinrc", "Plugins", "hidecursorEnabled", "true")])
        self.values["InactivityDuration"] = "8"
        self.cursor = "(false,)"
        self.assertIn("Kept newer edits", self.change("cursor", undo=True))
        self.assertEqual(self.values, {"HideOnTyping": "false", "InactivityDuration": "8"})

    def test_existing_settings_and_unsupported_desktops_cannot_be_adopted(self):
        self.defaults = {"Autolock": "false", "LockOnResume": "false"}
        self.cursor = "(false,)"
        self.assertEqual(self.options()["lock"]["state"], "already")
        self.assertEqual(self.options()["cursor"]["state"], "unavailable")
        with patch.dict(os.environ, XDG_CURRENT_DESKTOP="GNOME", KDE_FULL_SESSION="false"):
            self.assertTrue(all(o["state"] == "unavailable" for o in self.options().values()))
        self.assertFalse(self.writes or self.launched)
        self.which.side_effect = lambda name: None
        self.assertEqual(self.options()["lock"]["state"], "unavailable")

    def test_stale_plasma_review_and_inactive_desktop_fail_closed(self):
        params = dict(feature="lock", review=self.options()["lock"]["review"], undo=False,
                      confirm=True, accept_risk=True)
        self.values["Autolock"] = "false"
        self.assertEqual(self.request("console_apply", **params)["error"]["code"], "review_changed")
        self.desktop.return_value = "Use the local desktop."
        self.calls.reset_mock()
        self.assertTrue(all(o["state"] == "unavailable" for o in self.options().values()))
        self.assertEqual(self.request("console_apply", **params)["error"]["code"], "session_unavailable")
        self.calls.assert_not_called()
        self.assertFalse(self.writes or self.launched)

    def test_login_delegates_to_detected_kde_module_and_replays_only_receipt(self):
        for manager, module in (("sddm.service", "kcm_sddm"), ("plasmalogin.service", "kcm_plasmalogin")):
            self.manager = manager
            operation = str(uuid4())
            self.assertIn("KDE Login Screen", self.change("login", operation_id=operation))
            self.change("login", operation_id=operation)
            self.assertEqual(self.launched[-1][-3:], ["--", "/usr/bin/systemsettings", module])
        self.assertEqual(len(self.launched), 2)
        self.assertFalse(self.writes)
        self.modules = "kcm_plasmalogin_extra - different"
        self.assertEqual(self.options()["login"]["state"], "unavailable")
        self.manager = "unknown.service"
        self.assertEqual(self.options()["login"]["state"], "unavailable")

    def test_stale_manager_never_opens_a_different_login_module(self):
        review = self.options()["login"]["review"]
        self.manager = "sddm.service"
        result = self.request("console_apply", feature="login", undo=False, confirm=True, accept_risk=True, review=review)
        self.assertEqual(result["error"]["code"], "review_changed")
        self.assertFalse(self.launched)

    def test_partial_failure_rolls_back_and_retains_undo_if_rollback_fails(self):
        self.failed.add(("LockOnResume", "false"))
        args = dict(feature="lock", undo=False, confirm=True, accept_risk=True, review=self.options()["lock"]["review"])
        self.assertIn("Rolled back", self.request("console_apply", **args)["error"]["message"])
        self.assertEqual(self.values, {})
        self.assertFalse(console._record("lock").exists())
        self.failed.add(("Autolock", "--delete"))
        self.assertIn("restore", self.request("console_apply", **args)["error"]["message"])
        self.assertEqual(self.values, {"Autolock": "false"})
        self.failed.clear()
        self.change("lock", undo=True)
        self.assertEqual(self.values, {})

    def test_rollback_does_not_restore_a_concurrent_edit_to_an_unwritten_key(self):
        plan = console.inspect("lock")
        self.values["LockOnResume"] = "false"
        with self.assertRaisesRegex(RuntimeError, "Rolled back"):
            console.apply("lock", plan, False)
        self.assertEqual(self.values, {"LockOnResume": "false"})
        self.assertFalse(console._record("lock").exists())

    def test_malformed_recovery_and_redirected_config_are_preserved(self):
        record = console._record("lock")
        record.parent.mkdir()
        for values in ({"Lock": "false"}, {"Autolock": "--other"}, {"Autolock": []}, {}):
            record.write_text(json.dumps(values))
            self.assertEqual(self.options()["lock"]["state"], "unavailable")
            self.assertEqual(json.loads(record.read_text()), values)
        record.unlink()
        (self.home / "kscreenlockerrc").symlink_to(self.home / "unrelated")
        self.assertEqual(self.options()["lock"]["state"], "unavailable")
        self.assertFalse(self.writes)
