"""Exercise the Decky boundary without Steam, hardware, or a user bus."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import signal
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch


SOURCE = Path(__file__).resolve().parents[1] / "plugins/decky/main.py"
SPEC = importlib.util.spec_from_file_location("button_buddy_decky", SOURCE)
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


class EnvironmentTests(unittest.TestCase):
    def test_use_decky_host_identity_and_private_bus_not_loader_environment(self):
        account = SimpleNamespace(pw_dir="/home/chris", pw_name="chris")
        private = SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=1001)
        with patch.object(bridge.os, "geteuid", return_value=1001), \
                patch.object(bridge.pwd, "getpwuid", return_value=account), \
                patch.object(bridge.Path, "lstat", return_value=private), \
                patch.dict(os.environ, {"HOME": "/root", "USER": "root",
                                        "PYTHONPATH": "/loader/modules", "DISPLAY": ":99",
                                        "XDG_CONFIG_HOME": "/root/.config",
                                        "DECKY_USER": "chris", "DECKY_USER_HOME": "/home/chris"}, clear=True):
            environment = bridge.user_environment()
        self.assertEqual(environment["HOME"], "/home/chris")
        self.assertEqual(environment["USER"], "chris")
        self.assertEqual(environment["XDG_RUNTIME_DIR"], "/run/user/1001")
        self.assertEqual(environment["DBUS_SESSION_BUS_ADDRESS"], "unix:path=/run/user/1001/bus")
        self.assertNotIn("PYTHONPATH", environment)
        self.assertNotIn("DISPLAY", environment)
        self.assertNotIn("XDG_CONFIG_HOME", environment)

    def test_root_is_rejected_before_any_home_is_used(self):
        with patch.object(bridge.os, "geteuid", return_value=0), \
                patch.object(bridge.pwd, "getpwuid") as lookup:
            with self.assertRaises(bridge.BridgeError) as raised:
                bridge.user_environment()
        self.assertEqual(raised.exception.code, "wrong_user")
        lookup.assert_not_called()

    def test_mismatched_decky_account_is_rejected(self):
        account = SimpleNamespace(pw_dir="/home/chris", pw_name="chris")
        with patch.object(bridge.os, "geteuid", return_value=1001), \
                patch.object(bridge.pwd, "getpwuid", return_value=account), \
                patch.dict(os.environ, {"DECKY_USER": "different"}, clear=True):
            with self.assertRaisesRegex(bridge.BridgeError, "same desktop user"):
                bridge.user_environment()

    def test_public_foreign_or_symlink_runtime_directories_are_rejected(self):
        account = SimpleNamespace(pw_dir="/home/chris", pw_name="chris")
        for mode, owner in ((stat.S_IFDIR | 0o755, 1001),
                            (stat.S_IFDIR | 0o700, 0), (stat.S_IFLNK | 0o700, 1001)):
            with self.subTest(mode=mode, owner=owner), \
                    patch.object(bridge.os, "geteuid", return_value=1001), \
                    patch.object(bridge.pwd, "getpwuid", return_value=account), \
                    patch.object(bridge.Path, "lstat", return_value=SimpleNamespace(st_mode=mode, st_uid=owner)), \
                    patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(bridge.BridgeError) as raised:
                    bridge.user_environment()
            self.assertEqual(raised.exception.code, "session_unavailable")

    def test_user_manager_values_are_allowlisted_and_parsed_as_data(self):
        base = {"HOME": "/home/chris", "PATH": "/usr/bin"}
        environment = bridge.session_environment(base, b'''HOME=/root
PATH=/unsafe
PYTHONPATH=/unsafe
LD_PRELOAD=/unsafe.so
DBUS_SESSION_BUS_ADDRESS=unix:path=/root/bus
WAYLAND_DISPLAY=wayland-1
DISPLAY=:2
XDG_CURRENT_DESKTOP=KDE
KDE_SESSION_VERSION=6
XDG_CONFIG_HOME='/home/chris/custom settings'
XDG_DATA_HOME=relative/path
XAUTHORITY='$(touch /tmp/should-not-exist)'
XDG_STATE_HOME='unterminated
''')
        self.assertEqual(environment["HOME"], base["HOME"])
        self.assertEqual(environment["PATH"], base["PATH"])
        self.assertEqual(environment["WAYLAND_DISPLAY"], "wayland-1")
        self.assertEqual(environment["XDG_CONFIG_HOME"], "/home/chris/custom settings")
        self.assertEqual(environment["XAUTHORITY"], "$(touch /tmp/should-not-exist)")
        self.assertEqual(environment["KDE_SESSION_VERSION"], "6")
        for key in ("PYTHONPATH", "LD_PRELOAD", "DBUS_SESSION_BUS_ADDRESS", "XDG_DATA_HOME", "XDG_STATE_HOME"):
            self.assertNotIn(key, environment)

    def test_discovery_prefers_supported_home_install_over_native_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp) / ".local/bin/8bitdo-linux"
            executable.parent.mkdir(parents=True)
            executable.write_text("#!/bin/sh\nexit 0\n")
            executable.chmod(0o755)
            environment = {"HOME": tmp, "PATH": "/unrelated"}
            self.assertEqual(bridge.installed_command(environment), str(executable))

    def test_missing_core_has_install_guidance(self):
        with patch.object(bridge.Path, "is_file", return_value=False):
            with self.assertRaises(bridge.BridgeError) as raised:
                bridge.installed_command({"HOME": "/home/chris"})
        self.assertEqual(raised.exception.code, "core_missing")


class ResponseTests(unittest.TestCase):
    def test_success_and_structured_core_errors_pass_through(self):
        for code, value in ((0, {"api_version": 1, "ok": True, "result": {"version": "1"}}),
                            (1, bridge.failure("conflict", "Reload the settings first."))):
            with self.subTest(value=value):
                self.assertEqual(bridge.response(code, json.dumps(value).encode(), b""), value)

    def test_old_cli_and_future_api_explain_the_version_mismatch(self):
        cases = ((2, b"", b"error: argument command: invalid choice: 'api'"),
                 (0, b'{"api_version":2,"ok":true,"result":{}}', b""))
        for response in cases:
            with self.subTest(response=response), self.assertRaises(bridge.BridgeError) as raised:
                bridge.response(*response)
            self.assertEqual(raised.exception.code, "incompatible_core")

    def test_malformed_responses_and_false_success_are_rejected(self):
        for code, output in ((0, b"not json"),
                             (1, b'{"api_version":1,"ok":true,"result":{}}'),
                             (0, b'{"api_version":1,"ok":true,"result":[]}'),
                             (0, b'{"api_version":1,"ok":false,"error":{"code":9}}'),
                             (0, b'{"api_version":1,"ok":1}')):
            with self.subTest(output=output), self.assertRaises(bridge.BridgeError) as raised:
                bridge.response(code, output, b"")
            self.assertEqual(raised.exception.code, "invalid_response")


class RequestTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.environment = {"HOME": "/home/chris", "PATH": "/usr/bin"}
        self.success = {"api_version": 1, "ok": True, "result": {"message": "Saved"}}

    async def test_one_fixed_argv_and_json_stdin_for_a_mutation(self):
        run = AsyncMock(side_effect=[(0, b"WAYLAND_DISPLAY=wayland-0\n", b""),
                                     (0, json.dumps(self.success).encode(), b"")])
        parameters = {"changes": {"RESUME_DELAY": "3"}, "revision": "abc"}
        with patch.object(bridge, "user_environment", return_value=self.environment), \
                patch.object(bridge, "installed_command", return_value="/home/chris/.local/bin/button-buddy"), \
                patch.object(bridge, "execute", run):
            answer = await bridge.Plugin().request("settings", parameters)
        self.assertEqual(answer, self.success)
        self.assertEqual(run.await_count, 2)
        args = run.await_args_list[1].args
        self.assertEqual(args[0], ["/home/chris/.local/bin/button-buddy", "api"])
        self.assertEqual(args[1]["WAYLAND_DISPLAY"], "wayland-0")
        self.assertEqual(json.loads(args[2]), {"api_version": 1, "action": "settings", "parameters": parameters})

    async def test_invalid_inputs_never_execute_a_command(self):
        with patch.object(bridge, "execute", AsyncMock()) as run:
            for action, parameters in (("sh", {}), ("status; touch /tmp/x", {}),
                                       ("status", []), ("status", {"x": float("nan")}),
                                       ("status", {"x": "a" * bridge.MAX_REQUEST})):
                with self.subTest(action=action, parameters_type=type(parameters)):
                    answer = await bridge.Plugin().request(action, parameters)
                    self.assertFalse(answer["ok"])
            run.assert_not_awaited()

    async def test_missing_user_manager_never_runs_the_mutating_core(self):
        with patch.object(bridge, "user_environment", return_value=self.environment), \
                patch.object(bridge, "installed_command", return_value="/usr/bin/button-buddy"), \
                patch.object(bridge, "execute", AsyncMock(return_value=(1, b"", b"No bus"))) as run:
            answer = await bridge.Plugin().request("listener", {"enabled": False})
        self.assertEqual(answer["error"]["code"], "session_unavailable")
        self.assertEqual(run.await_count, 1)

    async def test_failed_action_is_returned_once_without_retry(self):
        run = AsyncMock(side_effect=[(0, b"", b""),
                                     bridge.BridgeError("timeout", "Check status before retrying.")])
        with patch.object(bridge, "user_environment", return_value=self.environment), \
                patch.object(bridge, "installed_command", return_value="/usr/bin/button-buddy"), \
                patch.object(bridge, "execute", run):
            answer = await bridge.Plugin().request("refresh_display", {"confirm": True})
        self.assertEqual(answer["error"]["code"], "timeout")
        self.assertEqual(run.await_count, 2)

    async def test_mutations_are_serialized_and_lifecycle_never_touches_services(self):
        in_flight = 0
        peak = 0

        async def run(argv, environment, data=b"", timeout=135):
            nonlocal in_flight, peak
            in_flight += 1
            peak = max(peak, in_flight)
            await asyncio.sleep(0)
            in_flight -= 1
            return (0, json.dumps(self.success).encode() if argv[-1] == "api" else b"", b"")

        plugin = bridge.Plugin()
        with patch.object(bridge, "user_environment", return_value=self.environment), \
                patch.object(bridge, "installed_command", return_value="/usr/bin/button-buddy"), \
                patch.object(bridge, "execute", AsyncMock(side_effect=run)) as execute:
            await asyncio.gather(plugin.request("listener", {"enabled": False}),
                                 plugin.request("receiver", {"enabled": False}))
            self.assertEqual(peak, 1)
            execute.reset_mock()
            await plugin._main()
            await plugin._unload()
            await plugin._uninstall()
            execute.assert_not_awaited()

    async def test_status_and_operation_queries_finish_while_a_mutation_is_pending(self):
        entered, release = asyncio.Event(), asyncio.Event()
        actions = []

        async def run(argv, environment, data=b"", timeout=135):
            if argv[-1] != "api":
                return 0, b"", b""
            action = json.loads(data)["action"]
            actions.append(action)
            if action == "listener":
                entered.set()
                await release.wait()
            return 0, json.dumps(self.success).encode(), b""

        plugin = bridge.Plugin()
        with patch.object(bridge, "user_environment", return_value=self.environment), \
                patch.object(bridge, "installed_command", return_value="/usr/bin/button-buddy"), \
                patch.object(bridge, "execute", AsyncMock(side_effect=run)):
            mutation = asyncio.create_task(plugin.request("listener", {"enabled": False}))
            try:
                await asyncio.wait_for(entered.wait(), timeout=1)
                answers = await asyncio.wait_for(asyncio.gather(plugin.request("status"),
                    plugin.request("operation_status", {"id": "c348a9de-5a33-4763-a662-8a02c4b1cedc"})), timeout=1)
                self.assertEqual(answers, [self.success, self.success])
                self.assertFalse(mutation.done())
                self.assertEqual(set(actions), {"listener", "status", "operation_status"})
            finally:
                release.set()
                await mutation


class SubprocessTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_subprocess_round_trips_stdin_without_shell_interpolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            environment = {"HOME": tmp, "PATH": "/usr/bin:/bin"}
            payload = b'{"text":"$(echo unsafe); `echo unsafe`"}'
            code, stdout, stderr = await bridge.execute(
                [sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
                environment, payload, timeout=3)
        self.assertEqual((code, stdout, stderr), (0, payload, b""))

    async def test_stdout_and_stderr_are_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fd in (1, 2):
                with self.subTest(fd=fd), self.assertRaises(bridge.BridgeError) as raised:
                    await asyncio.wait_for(bridge.execute(
                        [sys.executable, "-c", f"import os; os.write({fd}, b'x' * 1048576)"],
                        {"HOME": tmp}, timeout=3), timeout=5)
                self.assertEqual(raised.exception.code, "response_too_large")

    async def test_timeout_terminates_child_and_returns_actionable_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(bridge.BridgeError) as raised:
                await asyncio.wait_for(bridge.execute(
                    [sys.executable, "-c", "import time; time.sleep(30)"],
                    {"HOME": tmp}, timeout=0.05), timeout=4)
        self.assertEqual(raised.exception.code, "timeout")

    async def test_timeout_terminates_descendant_after_its_parent_exits(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / "descendant.pid"
            child = ("import os,signal,sys,time; from pathlib import Path; "
                     "signal.signal(signal.SIGINT, signal.SIG_IGN); "
                     "Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)")
            parent = ("import subprocess,sys; "
                      "subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2]])")
            try:
                with patch.object(bridge, "STOP_GRACE", 0.1), self.assertRaises(bridge.BridgeError) as raised:
                    await asyncio.wait_for(bridge.execute(
                        [sys.executable, "-c", parent, child, str(pidfile)],
                        {"HOME": tmp}, timeout=0.3), timeout=4)
                self.assertEqual(raised.exception.code, "timeout")
                descendant = int(pidfile.read_text())
                state = Path(f"/proc/{descendant}/stat")
                # An orphan may briefly be a zombie until the system reaps it.
                if state.exists():
                    self.assertEqual(state.read_text().rsplit(")", 1)[1].split()[0], "Z")
            finally:
                if pidfile.exists():
                    try:
                        os.kill(int(pidfile.read_text()), signal.SIGKILL)
                    except ProcessLookupError:
                        pass

    async def test_timeout_allows_the_child_to_finish_restoration(self):
        with tempfile.TemporaryDirectory() as tmp:
            restored = Path(tmp) / "restored"
            script = ("import signal,sys,time\nfrom pathlib import Path\n"
                      "def restore(signum, frame):\n"
                      "    time.sleep(0.1)\n"
                      "    Path(sys.argv[1]).write_text('restored')\n"
                      "    sys.exit(0)\n"
                      "signal.signal(signal.SIGINT, restore)\n"
                      "time.sleep(30)\n")
            with patch.object(bridge, "STOP_GRACE", 1), self.assertRaises(bridge.BridgeError):
                await asyncio.wait_for(bridge.execute(
                    [sys.executable, "-c", script, str(restored)],
                    {"HOME": tmp}, timeout=0.3), timeout=4)
            self.assertEqual(restored.read_text(), "restored")

    async def test_timeout_leaves_a_separately_launched_application_running(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / "application.pid"
            application = ("import os,sys,time; from pathlib import Path; "
                           "Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)")
            launcher = ("import subprocess,sys,time; "
                        "subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2]], "
                        "start_new_session=True, stdin=subprocess.DEVNULL, "
                        "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(30)")
            try:
                with self.assertRaises(bridge.BridgeError):
                    await asyncio.wait_for(bridge.execute(
                        [sys.executable, "-c", launcher, application, str(pidfile)],
                        {"HOME": tmp}, timeout=0.3), timeout=4)
                detached = int(pidfile.read_text())
                os.kill(detached, 0)
                self.assertNotEqual(Path(f"/proc/{detached}/stat").read_text().rsplit(")", 1)[1].split()[0], "Z")
            finally:
                if pidfile.exists():
                    try:
                        os.kill(int(pidfile.read_text()), signal.SIGKILL)
                    except ProcessLookupError:
                        pass


if __name__ == "__main__":
    unittest.main()
