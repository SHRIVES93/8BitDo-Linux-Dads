"""Exercise the companion JSON boundary without Steam or controller hardware."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import VERSION, api, cli, config, reconnect, session, startup


def request(action="status", **parameters):
    return {"api_version": 1, "action": action, "parameters": parameters}


class ApiTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="buddy api ")))

        def mock(obj, name, *args, **kwargs):
            return stack.enter_context(patch.object(obj, name, *args, **kwargs))

        stack.enter_context(patch.dict(os.environ, {
            "HOME": str(self.home), "WAYLAND_DISPLAY": "wayland-test", "DISPLAY": ":7",
            "XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "wayland",
            "XDG_CONFIG_HOME": str(self.home / "config space"),
            "XDG_DATA_HOME": str(self.home / "data space"),
        }, clear=True))
        mock(config, "CONFIG", self.home / "config space/resume-display/config")
        mock(reconnect, "DIRECTORY", self.home / "config space/systemd/user")
        mock(session, "STEAM_HOOK", self.home / "unrelated-hook")
        # The receipt integration uses real private files. Match their actual
        # non-root owner instead of assuming every developer/runner is UID 1000.
        user_id = os.geteuid() or 1000
        self.euid = mock(api.os, "geteuid", return_value=user_id)
        self.uid = mock(api.os, "getuid", return_value=user_id)
        self.session_problem = mock(session, "desktop_problem", return_value=None)
        self.display_available = mock(api, "_display_available", return_value=True)
        self.desktop_available = mock(api, "_desktop_available", return_value=True)
        self.report = mock(api.doctor, "report", return_value={
            "schema": 1, "version": VERSION, "distribution": "cachyos", "desktop": "Plasma",
            "session": "wayland", "usb": [{"id": "2dc8:2031", "gamepad": True,
                                             "xpad": True, "wake": "enabled"}],
            "guidance": [], "watcher": "inactive", "listener": "active",
        })
        self.units = {
            session.UNIT: {"ActiveState": "active", "UnitFileState": "enabled"},
            reconnect.UNIT: {"ActiveState": "inactive", "UnitFileState": "disabled"},
        }
        self.resolve_port = mock(reconnect, "resolve_port", return_value="1-2")
        self.unit = mock(session, "unit_state", side_effect=lambda name: self.units[name].copy())
        self.refresh = mock(api.display, "dpms_refresh")
        self.run = mock(api.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", ""))

    def invoke(self, payload, *, raw=False, through_cli=False):
        incoming = io.StringIO(payload if raw else json.dumps(payload))
        outgoing, diagnostic = io.StringIO(), io.StringIO()
        with patch.object(sys, "stdin", incoming), redirect_stdout(outgoing), redirect_stderr(diagnostic):
            if through_cli:
                with patch.object(sys, "argv", ["button-buddy", "api"]):
                    code = cli.main()
            else:
                code = api.main()
        lines = outgoing.getvalue().splitlines()
        self.assertEqual(len(lines), 1, outgoing.getvalue())
        result = json.loads(lines[0])
        self.assertEqual(result["api_version"], 1)
        self.assertEqual(code, 0 if result["ok"] else 1)
        return result, diagnostic.getvalue()

    def assert_no_actions(self):
        self.run.assert_not_called()
        self.refresh.assert_not_called()
        self.assertFalse(config.CONFIG.exists())
        self.assertFalse(startup.profile().exists())
        self.assertFalse(startup.launcher().exists())

    def test_cli_registers_one_read_only_json_status_request(self):
        result, diagnostic = self.invoke(request(), through_cli=True)
        self.assertTrue(result["ok"])
        state = result["result"]
        from tools import protocol_contract
        self.assertTrue(protocol_contract.validate(protocol_contract.schema(), state))
        self.assertEqual(state["version"], VERSION)
        self.assertRegex(state["revision"], r"^[0-9a-f]{64}$")
        self.assertEqual(state["settings"], config.load())
        self.assertTrue(state["services"]["listener"]["active"])
        self.assertEqual(state["services"]["listener"]["state"], "active")
        self.assertEqual(state["receiver"], {"id": None, "trigger": None, "port": None})
        self.assertEqual(state["startup"], {"enabled": False, "saved": False, "error": None})
        self.assertEqual(diagnostic, "")
        self.report.assert_called_once_with(include_decky=False, user_units=self.units)
        self.assertEqual(self.unit.call_count, 2)
        self.assert_no_actions()
        self.assertFalse(config.CONFIG.parent.exists())

    def test_unreadable_settings_preserve_status_and_file_without_defaulting(self):
        config.CONFIG.parent.mkdir(parents=True)
        original = "RESUME_DELAY=broken\n"
        config.CONFIG.write_text(original)
        result, _ = self.invoke(request())
        self.assertTrue(result["ok"])
        state = result["result"]
        self.assertEqual(state["settings"], {})
        self.assertEqual(state["revision"], "")
        self.assertFalse(state["capabilities"]["settings"])
        self.assertFalse(state["capabilities"]["receiver"])
        self.assertEqual(state["health"]["settings"]["reason"], "settings_unreadable")
        self.assertEqual(config.CONFIG.read_text(), original)
        self.assertEqual(state["diagnostics"]["distribution"], "cachyos")
        self.assertFalse(startup.profile().exists())
        self.run.assert_not_called()

    def test_unreadable_settings_allow_explicit_listener_disable_but_block_enable(self):
        config.CONFIG.parent.mkdir(parents=True)
        original = "RESUME_DELAY=broken\n"
        config.CONFIG.write_text(original)
        result, _ = self.invoke(request("listener", enabled=False))
        self.assertTrue(result["ok"])
        self.run.assert_called_once()
        self.assertEqual(self.run.call_args.args[0][-1], "disable")
        self.assertEqual(config.CONFIG.read_text(), original)
        self.run.reset_mock()
        result, _ = self.invoke(request("listener", enabled=True))
        self.assertEqual(result["error"]["code"], "settings_unreadable")
        self.assertEqual(config.CONFIG.read_text(), original)
        self.run.assert_not_called()

    def test_unavailable_manager_does_not_hide_settings_or_look_stopped(self):
        self.unit.side_effect = OSError("bus unavailable")
        result, _ = self.invoke(request())
        self.assertTrue(result["ok"])
        state = result["result"]
        self.assertEqual(state["services"]["receiver"]["state"], "unknown")
        self.assertFalse(state["services"]["receiver"]["enablement_known"])
        self.assertFalse(state["capabilities"]["listener"])
        self.assertEqual(state["settings"], config.load())
        self.assert_no_actions()

    def test_failed_optional_diagnostics_do_not_hide_service_health(self):
        self.report.side_effect = OSError("optional probe failed")
        self.units[reconnect.UNIT] = {"LoadState": "not-found"}
        self.units[session.UNIT] = {"ActiveState": "failed", "UnitFileState": "enabled"}
        result, _ = self.invoke(request())
        state = result["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(state["services"]["receiver"]["state"], "missing")
        self.assertEqual(state["services"]["listener"]["state"], "failed")
        self.assertEqual(state["health"]["diagnostics"]["reason"], "diagnostics_unavailable")
        self.assert_no_actions()

    def test_exact_receiver_port_is_revalidated_before_cli_dispatch(self):
        result, _ = self.invoke(request("receiver", enabled=True, id="2dc8:2031", trigger="xbox", port="1-2"))
        self.assertTrue(result["ok"])
        self.resolve_port.assert_called_once_with("2dc8:2031", "1-2")
        self.assertIn("--port", self.run.call_args.args[0])
        self.run.reset_mock()
        self.resolve_port.side_effect = ValueError("Ambiguous receiver selection.")
        result, _ = self.invoke(request("receiver", enabled=True, id="2dc8:2031", trigger="xbox"))
        self.assertFalse(result["ok"])
        self.run.assert_not_called()

    @unittest.skipIf(os.geteuid() == 0, "Real operation receipts require a regular account")
    def test_operation_receipt_survives_a_second_request_without_repeating_the_action(self):
        operation_id = "c348a9de-5a33-4763-a662-8a02c4b1cedc"
        payload = request("listener", enabled=False, operation_id=operation_id)
        first, _ = self.invoke(payload)
        second, _ = self.invoke(payload)
        self.assertTrue(first["ok"], first)
        self.assertEqual(first, second)
        self.run.assert_called_once()
        receipt, _ = self.invoke(request("operation_status", id=operation_id))
        self.assertEqual(receipt["result"]["state"], "completed")
        self.assertTrue(receipt["result"]["result"]["ok"])
        conflict, _ = self.invoke(request("listener", enabled=True, operation_id=operation_id))
        self.assertEqual(conflict["error"]["code"], "operation_conflict")
        self.run.assert_called_once()

    def test_operation_ids_cannot_bypass_user_or_request_validation(self):
        operation_id = "c348a9de-5a33-4763-a662-8a02c4b1cedc"
        result, _ = self.invoke(request("status", operation_id=operation_id))
        self.assertFalse(result["ok"])
        result, _ = self.invoke({**request("listener", enabled=False, operation_id=operation_id), "action": []})
        self.assertFalse(result["ok"])
        self.euid.return_value = 0
        result, _ = self.invoke(request("listener", enabled=False, operation_id=operation_id))
        self.assertEqual(result["error"]["code"], "wrong_user")
        self.assertFalse((config.CONFIG.parent / "operations").exists())
        self.assert_no_actions()

    def test_status_uses_managed_receiver_and_reports_login_profile_conflicts(self):
        with patch.object(reconnect, "managed_receiver", return_value=["2dc8:2031", "connect"]), \
                patch.object(startup, "enabled", return_value=True), \
                patch.object(startup, "read_profile", side_effect=ValueError("Review saved setup.")):
            result, _ = self.invoke(request())
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["receiver"], {"id": "2dc8:2031", "trigger": "connect", "port": None})
        self.assertEqual(result["result"]["startup"]["error"], "Review saved setup.")
        self.assertIn("Review saved setup.", result["result"]["warnings"])
        self.run.assert_not_called()

    def test_status_keeps_foreign_receiver_units_read_only_and_unavailable(self):
        with patch.object(reconnect, "managed_receiver", side_effect=ValueError("Custom controller watcher.")):
            result, _ = self.invoke(request())
        self.assertTrue(result["ok"])
        self.assertFalse(result["result"]["capabilities"]["receiver"])
        self.assertIn("Custom controller watcher.", result["result"]["warnings"])
        self.assert_no_actions()

    def test_invalid_envelopes_versions_and_actions_do_not_execute(self):
        cases = [None, [], {}, {**request(), "extra": True},
                 {**request(), "api_version": 2}, {**request(), "api_version": True},
                 {**request(), "api_version": "1"}, {**request(), "parameters": []},
                 {**request(), "action": []}, request("sh"),
                 request("status; touch /tmp/buddy-should-not-run"), request("status", extra=True)]
        for payload in cases:
            with self.subTest(payload=payload):
                result, _ = self.invoke(payload)
                self.assertFalse(result["ok"])
                self.assertIn(result["error"]["code"], ("invalid_request", "unsupported_api"))
        self.assert_no_actions()

    def test_main_bounds_stdin_and_rejects_invalid_json_multiple_requests_and_unicode_size(self):
        class BoundedInput(io.StringIO):
            def read(inner_self, size=-1):
                self.assertEqual(size, api.MAX_REQUEST + 1)
                return super().read(size)

        for raw in ("", "not json", json.dumps(request()) + json.dumps(request()),
                    " " * (api.MAX_REQUEST + 10),
                    json.dumps(request("status", extra="é" * api.MAX_REQUEST), ensure_ascii=False)):
            with self.subTest(length=len(raw)), patch.object(sys, "stdin", BoundedInput(raw)), \
                    redirect_stdout(io.StringIO()) as output:
                self.assertEqual(api.main(), 1)
                result = json.loads(output.getvalue())
                self.assertEqual(result["error"]["code"], "invalid_request")
        self.assert_no_actions()

    def test_root_and_mismatched_real_effective_users_are_rejected(self):
        for uid, euid in ((0, 0), (1000, 0), (1000, 1001)):
            with self.subTest(uid=uid, euid=euid):
                self.uid.return_value, self.euid.return_value = uid, euid
                result, _ = self.invoke(request())
                self.assertEqual(result["error"]["code"], "wrong_user")
        self.assert_no_actions()

    def test_settings_write_returns_a_new_revision_and_preserves_unedited_fields(self):
        original, revision = config.snapshot()
        result, _ = self.invoke(request("settings", changes={"RESUME_DELAY": "12"}, revision=revision))
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["settings"], {**original, "RESUME_DELAY": "12"})
        self.assertNotEqual(result["result"]["revision"], revision)
        self.assertEqual(config.load()["RESUME_DELAY"], "12")
        self.run.assert_not_called()

    def test_stale_settings_do_not_overwrite_desktop_changes(self):
        _, revision = config.snapshot()
        config.save({"RESUME_DELAY": "11"})
        before = config.CONFIG.read_bytes()
        result, _ = self.invoke(request("settings", changes={"START_STEAM": "1"}, revision=revision))
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["code"], "settings_conflict")
        self.assertEqual(config.CONFIG.read_bytes(), before)
        self.run.assert_not_called()

    def test_only_common_settings_and_valid_values_can_be_written(self):
        _, revision = config.snapshot()
        for changes in ({}, [], {"STEAM_CLIENT": "flatpak"}, {"REFRESH_DISPLAY_MODE": "1"},
                        {"KSCREEN_OUTPUT": "HDMI-A-1"}, {"START_STEAM": True},
                        {"RESUME_DELAY": "99"}, {"RESUME_DELAY": "5; touch /tmp/nope"}):
            with self.subTest(changes=changes):
                result, _ = self.invoke(request("settings", changes=changes, revision=revision))
                self.assertFalse(result["ok"])
        result, _ = self.invoke(request("settings", changes={"START_STEAM": "1"}, revision="not-a-revision"))
        self.assertFalse(result["ok"])
        self.assert_no_actions()

    def test_refresh_reuses_existing_display_path_and_keeps_progress_off_stdout(self):
        self.refresh.side_effect = lambda **_: print("Display power restored.")
        result, diagnostic = self.invoke(request("refresh_display", confirm=True))
        self.assertTrue(result["ok"])
        self.refresh.assert_called_once_with(apply=True)
        self.assertIn("Display power restored.", diagnostic)
        self.run.assert_not_called()

    def test_confirmation_and_parameter_types_are_enforced_before_mutation(self):
        invalid = [request("refresh_display"), request("refresh_display", confirm=False),
                   request("refresh_display", confirm=1), request("refresh_display", confirm=True, argv=["sh"]),
                   request("listener", enabled=1), request("listener", enabled="yes"),
                   request("listener", enabled=True, command="sh"),
                   request("receiver", enabled=True, id="2dc8:2031", trigger="xbox; sh"),
                   request("receiver", enabled=True, id="2dc8:2031; sh", trigger="xbox"),
                   request("receiver", enabled=False, id="2dc8:2031"),
                   request("startup", operation="restore", confirm=False),
                   request("startup", operation="restore; sh", confirm=True),
                   request("open_desktop", command="sh")]
        for payload in invalid:
            with self.subTest(payload=payload):
                result, _ = self.invoke(payload)
                self.assertFalse(result["ok"])
        self.assert_no_actions()

    def test_actions_require_active_graphical_session(self):
        self.session_problem.return_value = "Linux reports your desktop session as inactive."
        for payload in (request("refresh_display", confirm=True), request("listener", enabled=False),
                        request("receiver", enabled=False), request("startup", operation="restore", confirm=True),
                        request("open_desktop")):
            with self.subTest(action=payload["action"]):
                result, _ = self.invoke(payload)
                self.assertEqual(result["error"]["code"], "session_unavailable")
                self.assertEqual(result["error"]["message"], self.session_problem.return_value)
        result, _ = self.invoke(request())
        self.assertTrue(result["ok"])
        self.assertTrue(all(result["result"]["capabilities"][key] is False
                            for key in ("refresh_display", "open_desktop", "receiver")))
        self.assert_no_actions()

    def test_inactive_desktop_status_and_open_request_work_while_physical_actions_stay_blocked(self):
        problem = "Remote Desktop keeps this desktop out of the foreground. Hardware controls require a local desktop."
        self.session_problem.side_effect = lambda *, require_active=True: problem if require_active else None
        response, _ = self.invoke(request())
        state = response["result"]
        self.assertTrue(state["capabilities"]["open_desktop"])
        self.assertFalse(state["capabilities"]["refresh_display"])
        self.assertFalse(state["capabilities"]["receiver"])
        self.assertFalse(state["capabilities"]["listener"])
        self.assertFalse(state["capabilities"]["startup"])
        self.assertIn(problem, state["warnings"])
        self.assert_no_actions()

        response, _ = self.invoke(request("open_desktop"))
        self.assertTrue(response["ok"])
        self.run.assert_called_once()
        self.run.reset_mock()
        for payload in (request("refresh_display", confirm=True), request("listener", enabled=False),
                        request("receiver", enabled=False), request("startup", operation="restore", confirm=True)):
            with self.subTest(action=payload["action"]):
                response, _ = self.invoke(payload)
                self.assertEqual(response["error"]["code"], "session_unavailable")
                self.assertEqual(response["error"]["message"], problem)
        self.assert_no_actions()

    def test_missing_display_or_desktop_dependencies_disable_capabilities_and_actions(self):
        self.display_available.return_value = self.desktop_available.return_value = False
        result, _ = self.invoke(request())
        self.assertTrue(all(result["result"]["capabilities"][key] is False
                            for key in ("refresh_display", "open_desktop", "receiver")))
        for payload, code in ((request("refresh_display", confirm=True), "display_unavailable"),
                              (request("receiver", enabled=True, id="2dc8:2031", trigger="xbox"), "display_unavailable"),
                              (request("open_desktop"), "desktop_unavailable")):
            with self.subTest(action=payload["action"]):
                result, _ = self.invoke(payload)
                self.assertEqual(result["error"]["code"], code)
        self.assert_no_actions()

    def test_service_receiver_and_startup_actions_use_fixed_installed_cli_argv(self):
        cases = [(request("listener", enabled=True), ["enable"]),
                 (request("listener", enabled=False), ["disable"]),
                 (request("receiver", enabled=True, id="2dc8:2031", trigger="connect"),
                  ["reconnect", "enable", "--id", "2dc8:2031", "--port", "1-2", "--trigger", "connect", "--apply"]),
                 (request("receiver", enabled=False), ["reconnect", "disable", "--apply"])]
        cases += [(request("startup", operation=operation, confirm=True), ["startup", operation])
                  for operation in ("enable", "disable", "restore")]
        for payload, arguments in cases:
            with self.subTest(arguments=arguments):
                self.run.reset_mock()
                result, _ = self.invoke(payload)
                self.assertTrue(result["ok"], result)
                self.run.assert_called_once()
                call = self.run.call_args
                self.assertEqual(call.args[0], [sys.executable, str(api.ROOT / "bin/8bitdo-linux"), *arguments])
                self.assertEqual(call.kwargs["stdin"], subprocess.DEVNULL)
                self.assertTrue(call.kwargs["capture_output"])
                self.assertNotIn("shell", call.kwargs)
                self.assertGreater(call.kwargs["timeout"], 0)

    def test_custom_receiver_is_never_replaced_even_when_enable_is_requested(self):
        with patch.object(reconnect, "managed_receiver", side_effect=ValueError("Custom controller watcher. Left unchanged.")):
            result, _ = self.invoke(request("receiver", enabled=True, id="2dc8:2031", trigger="xbox"))
        self.assertFalse(result["ok"])
        self.assertIn("Custom controller", result["error"]["message"])
        self.assert_no_actions()

    def test_open_desktop_uses_separate_user_unit_with_allowlisted_session_environment(self):
        with patch.dict(os.environ, {"PYTHONPATH": "/untrusted", "XAUTHORITY": "/home/chris/auth file"}):
            result, _ = self.invoke(request("open_desktop"))
        self.assertTrue(result["ok"])
        call = self.run.call_args
        argv = call.args[0]
        self.assertEqual(Path(argv[0]).name, "systemd-run")
        self.assertEqual(argv[1:5], ["--user", "--quiet", "--collect", "--property=Type=exec"])
        self.assertEqual(argv[-4:], [sys.executable, "-I", str(api.ROOT / "bin/8bitdo-linux"), "gui"])
        self.assertIn("-i", argv)
        self.assertIn("WAYLAND_DISPLAY=wayland-test", argv)
        self.assertIn("XAUTHORITY=/home/chris/auth file", argv)
        self.assertIn("XDG_CONFIG_HOME=" + str(self.home / "config space"), argv)
        self.assertNotIn("PYTHONPATH", call.kwargs["env"])
        self.assertFalse(any(value.startswith("PYTHONPATH=") for value in argv))
        self.assertNotIn("shell", call.kwargs)
        self.assertEqual(call.kwargs["timeout"], 15)

    def test_command_failures_and_timeouts_return_bounded_error_envelopes(self):
        for value in (subprocess.CompletedProcess([], 1, "", "failure " + "x" * 5000),
                      subprocess.TimeoutExpired(["fixed-command"], 110)):
            with self.subTest(value_type=type(value)):
                if isinstance(value, Exception):
                    self.run.side_effect = value
                else:
                    self.run.return_value = value
                result, _ = self.invoke(request("listener", enabled=False))
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"]["code"], "action_failed")
                self.assertLessEqual(len(result["error"]["message"]), 2000)
                self.run.side_effect = None


class SessionGuardTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, {
            "DISPLAY": ":3", "WAYLAND_DISPLAY": "wayland-0",
            "XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "wayland",
        }, clear=True))
        stack.enter_context(patch.object(api.os, "getuid", return_value=1000))
        self.desktop = stack.enter_context(patch.object(api.doctor, "_desktop", return_value="Plasma"))
        self.sessions = {"1": (1000, {
            "Active": "yes", "Remote": "no", "Type": "wayland", "Desktop": "plasma", "Display": ":3", "State": "active",
        })}
        self.capture = stack.enter_context(patch.object(session, "capture", side_effect=self.command))

    def command(self, *argv):
        if argv == ("loginctl", "list-sessions", "--no-legend", "--no-pager"):
            return "\n".join(f"{name} {uid} player seat0 tty2" for name, (uid, _) in self.sessions.items())
        self.assertEqual(argv[:2], ("loginctl", "show-session"))
        self.assertTrue(all(option.startswith("--property=") for option in argv[3:]))
        # loginctl treats each selection as one literal name, unlike systemctl.
        selected = {option.removeprefix("--property=") for option in argv[3:]}
        return "\n".join(f"{key}={value}" for key, value in self.sessions[argv[2]][1].items()
                         if key in selected or (not selected and value != ""))

    def test_one_active_matching_plasma_login_is_accepted(self):
        for desktop in ("kde", "plasma", "plasmawayland", "plasma-wayland", "Plasma"):
            with self.subTest(desktop=desktop):
                self.sessions["1"][1]["Desktop"] = desktop
                self.assertTrue(api._graphical())

    def test_displayless_launch_explains_where_to_continue_after_ssh(self):
        with patch.dict(os.environ, {"SSH_TTY": "/dev/pts/1"}, clear=True):
            problem = session.desktop_problem(require_active=False)
            self.assertIn("SSH", problem)
            self.assertIn("TV or monitor", problem)
            self.capture.assert_not_called()

    def test_inactive_remote_tty_missing_and_mismatched_sessions_are_rejected(self):
        baseline = self.sessions["1"][1].copy()
        for patch_values in ({"Active": "no"}, {"Remote": "yes"}, {"Type": "tty"},
                             {"Desktop": "gamescope"}, {"Desktop": ""}, {"Desktop": "GNOME"},
                             {"Type": "x11"}, {"Remote": ""}):
            with self.subTest(properties=patch_values):
                self.sessions["1"] = (1000, {**baseline, **patch_values})
                self.assertFalse(api._graphical())
        self.sessions.clear()
        self.assertFalse(api._graphical())

    def test_two_local_graphical_logins_are_ambiguous_even_if_one_is_inactive(self):
        self.sessions["2"] = (1000, {**self.sessions["1"][1], "Active": "no", "Display": ":4"})
        self.assertFalse(api._graphical())
        self.assertIsNotNone(session.desktop_problem(require_active=False))

    def test_inactive_logged_in_desktop_can_open_browser_but_not_act_on_hardware(self):
        self.sessions["1"][1].update(Active="no", State="online")
        self.assertIsNone(session.desktop_problem(require_active=False))
        self.assertFalse(api._graphical())
        with self.assertRaises(api.RequestError) as failure:
            api._require_graphical()
        self.assertEqual(failure.exception.code, "session_unavailable")
        self.assertIn("Remote Desktop", str(failure.exception))
        self.assertIn("sign-in screen", str(failure.exception))
        self.assertIn("TV or monitor", str(failure.exception))
        api._require_graphical(require_active=False)

    def test_browser_launch_still_rejects_unverified_logged_out_and_mismatched_sessions(self):
        baseline = {**self.sessions["1"][1], "Active": "no", "State": "online"}
        for changes in ({"Active": ""}, {"Active": "unknown"}, {"State": "closing"},
                        {"State": ""}, {"State": "unknown"}, {"Remote": "yes"},
                        {"Remote": ""}, {"Type": "tty"}, {"Type": "x11"},
                        {"Desktop": "GNOME"}, {"Desktop": ""}):
            with self.subTest(properties=changes):
                self.sessions["1"] = (1000, {**baseline, **changes})
                self.assertIsNotNone(session.desktop_problem(require_active=False))
        self.sessions["1"] = (2000, baseline)
        self.assertIsNotNone(session.desktop_problem(require_active=False))

    def test_other_users_remote_sessions_and_ttys_do_not_select_another_desktop(self):
        self.sessions["2"] = (2000, {**self.sessions["1"][1], "Display": ":4"})
        self.sessions["3"] = (1000, {**self.sessions["1"][1], "Remote": "yes"})
        self.sessions["4"] = (1000, {**self.sessions["1"][1], "Type": "tty"})
        self.assertTrue(api._graphical())
        queried = [call.args[2] for call in self.capture.call_args_list if call.args[1] == "show-session"]
        self.assertNotIn("2", queried)

    def test_no_graphical_environment_is_rejected_without_session_queries(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(api._graphical())
            self.assertIsNotNone(session.desktop_problem(require_active=False))
        self.capture.assert_not_called()

    def test_missing_active_property_is_unverified_rather_than_known_inactive(self):
        self.sessions["1"][1].pop("Active")
        self.assertFalse(api._graphical())
        self.assertIn("could not confirm", session.desktop_problem())
        self.assertIn("could not confirm", session.desktop_problem(require_active=False))

    def test_x11_matches_the_selected_display_with_optional_screen_suffix(self):
        with patch.dict(os.environ, {"DISPLAY": ":3", "XDG_SESSION_TYPE": "x11"}, clear=True):
            self.sessions["1"][1].update(Type="x11", Desktop="plasmax11", Display=":3.0")
            self.assertTrue(api._graphical())
            self.sessions["1"][1]["Display"] = ":4"
            self.assertFalse(api._graphical())
            self.sessions["1"][1].update(Active="no", State="online")
            self.assertIsNotNone(session.desktop_problem(require_active=False))
            self.sessions["1"][1]["Display"] = ":3.0"
            self.assertIsNone(session.desktop_problem(require_active=False))

    def test_known_non_plasma_desktop_must_match_and_unknown_gamescope_is_rejected(self):
        self.desktop.return_value = "GNOME"
        self.sessions["1"][1]["Desktop"] = "gnome"
        self.assertTrue(api._graphical())
        self.desktop.return_value = "other"
        self.sessions["1"][1]["Desktop"] = "gamescope"
        self.assertFalse(api._graphical())


if __name__ == "__main__":
    unittest.main()
