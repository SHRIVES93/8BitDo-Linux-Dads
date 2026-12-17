"""Launcher boundaries: private credentials, session identity and idle-only updates."""
from contextlib import redirect_stdout
import fcntl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from src.button_buddy import api, browser_launch as launch, cli


class BrowserLauncherTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.runtime_dir = self.root / "runtime"
        self.runtime_dir.mkdir(mode=0o700)
        self.paths = SimpleNamespace(directory=self.runtime_dir,
                                     metadata=self.runtime_dir / "service.json",
                                     lock=self.runtime_dir / "service.lock")
        self.environment = {"HOME": str(self.root), "XDG_RUNTIME_DIR": str(self.runtime_dir),
                            "XDG_STATE_HOME": str(self.root / "state"), "DISPLAY": ":7",
                            "XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "x11"}
        self.env_patch = patch.dict(os.environ, self.environment, clear=True)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.runtime = SimpleNamespace(runtime_paths=Mock(return_value=self.paths),
                                       build_identity=lambda: "new-build", environment_identity=lambda _env: "desktop")
        runtime_patch = patch.object(launch, "runtime", return_value=self.runtime)
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)
        self.metadata = {"schema": 1, "pid": 54321, "port": 45123, "token": "a" * 43,
                         "version": "1.2.3", "build": "new-build", "root": str(launch.ROOT.resolve()),
                         "environment": "desktop"}

    def write_metadata(self, value=None):
        self.paths.metadata.write_text(json.dumps(self.metadata if value is None else value))
        self.paths.metadata.chmod(0o600)

    def test_default_gui_and_explicit_native_fallback_have_separate_handlers(self):
        with patch.object(launch, "launch", return_value=0) as browser:
            args = cli.parser().parse_args(["gui"])
            self.assertFalse(args.native)
            self.assertEqual(args.handler(args), 0)
            browser.assert_called_once_with(args)
        args = cli.parser().parse_args(["gui", "--native"])
        self.assertTrue(args.native)
        self.assertEqual(cli.parser().parse_args(["web-api"]).handler, cli.web_api)
        self.assertEqual(cli.parser().parse_args(["web-service"]).handler, cli.web_service)
        self.assertEqual(cli.parser().parse_args(["web-stop"]).handler, cli.web_stop)

    def test_only_reviewed_environment_reaches_isolated_service_command(self):
        with patch.dict(os.environ, {"PATH": "/untrusted", "PYTHONPATH": "/untrusted/python",
                                    "LD_PRELOAD": "/untrusted/lib.so", "BROWSER": "sh -c bad",
                                    "KDE_SESSION_VERSION": "6", "KDE_FULL_SESSION": "true",
                                    "XDG_CONFIG_DIRS": "/etc/xdg:/usr/share/kde-settings",
                                    "HTTPS_PROXY": "http://example.test", "XAUTHORITY": str(self.root / "$auth file")}):
            env = launch.desktop_environment()
            command = launch.transient_command(env, "web-service", unit=launch.UNIT)
        self.assertEqual(env["PATH"], launch.SYSTEM_PATH)
        self.assertEqual(env["KDE_SESSION_VERSION"], "6")
        self.assertEqual(env["KDE_FULL_SESSION"], "true")
        self.assertIn("KDE_SESSION_VERSION=6", command)
        self.assertIn("XDG_CONFIG_DIRS=/etc/xdg:/usr/share/kde-settings", command)
        self.assertFalse({"PYTHONPATH", "LD_PRELOAD", "BROWSER", "HTTPS_PROXY"} & set(env))
        self.assertIn("-i", command)
        self.assertIn("XAUTHORITY=" + str(self.root / "$$auth file"), command)
        self.assertIn("--unit=button-buddy-web.service", command)
        self.assertEqual(command[-3:], ["-I", str(launch.ROOT / "bin/8bitdo-linux"), "web-service"])
        self.assertFalse(any(value.startswith("--setenv=PATH=/untrusted") for value in command))
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative"}):
            self.assertRaises(RuntimeError, launch.desktop_environment)

    def test_metadata_rejects_public_symlinked_and_malformed_credentials(self):
        self.write_metadata()
        self.assertEqual(launch.read_metadata(), self.metadata)
        self.paths.metadata.chmod(0o644)
        self.assertRaises(RuntimeError, launch.read_metadata)
        self.paths.metadata.unlink()
        target = self.root / "target"
        target.write_text(json.dumps(self.metadata))
        target.chmod(0o600)
        self.paths.metadata.symlink_to(target)
        self.assertRaises(OSError, launch.read_metadata)
        self.paths.metadata.unlink()
        for change in ({"port": True}, {"port": 65536}, {"token": "secret\r\nheader"},
                       {"pid": 0}, {"schema": True}, {"environment": None}):
            with self.subTest(change=change):
                self.write_metadata({**self.metadata, **change})
                self.assertRaises(RuntimeError, launch.read_metadata)

    def test_matching_service_is_reused_without_any_manager_change(self):
        self.write_metadata()
        with patch.object(launch, "health", return_value={"active": 0, "queued": 0}), \
                patch.object(launch, "_control") as control, patch.object(launch, "_start") as start:
            self.assertEqual(launch.ensure_service(launch.desktop_environment()), self.metadata)
        control.assert_not_called()
        start.assert_not_called()

    def test_busy_previous_build_remains_available_without_interrupting_work(self):
        self.metadata["build"] = "old-build"
        self.write_metadata()
        with patch.object(launch, "health", return_value={"active": 1, "queued": 2}), \
                patch.object(launch, "_control") as control, patch.object(launch, "_start") as start, \
                redirect_stdout(io.StringIO()) as message:
            self.assertEqual(launch.ensure_service(launch.desktop_environment()), self.metadata)
        self.assertIn("finishing", message.getvalue())
        control.assert_not_called()
        start.assert_not_called()

    def test_busy_previous_desktop_is_not_reused_for_a_new_session(self):
        self.metadata["environment"] = "previous-desktop"
        self.write_metadata()
        with patch.object(launch, "health", return_value={"active": 1, "queued": 0}), \
                patch.object(launch, "_control") as control, patch.object(launch, "_start") as start:
            self.assertRaises(RuntimeError, launch.ensure_service, launch.desktop_environment())
        control.assert_not_called()
        start.assert_not_called()

    def test_idle_old_build_restarts_only_after_authenticated_shutdown(self):
        old = {**self.metadata, "build": "old-build"}
        with patch.object(launch, "read_metadata", side_effect=[old, self.metadata]), \
                patch.object(launch, "health", return_value={"active": 0, "queued": 0}), \
                patch.object(launch, "_control", return_value=True) as control, \
                patch.object(launch, "_wait_stopped") as waited, patch.object(launch, "_start") as start:
            env = launch.desktop_environment()
            self.assertEqual(launch.ensure_service(env), self.metadata)
        control.assert_called_once_with(old, "/api/shutdown", shutdown=True)
        waited.assert_called_once_with(old, env)
        start.assert_called_once_with(env)

    def test_operation_racing_shutdown_keeps_service_and_never_starts_another(self):
        old = {**self.metadata, "build": "old-build"}
        with patch.object(launch, "read_metadata", return_value=old), \
                patch.object(launch, "health", return_value={"active": 0, "queued": 0}), \
                patch.object(launch, "_control", return_value=False), \
                patch.object(launch, "_wait_stopped") as waited, patch.object(launch, "_start") as start, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(launch.ensure_service(launch.desktop_environment()), old)
        waited.assert_not_called()
        start.assert_not_called()

    def test_unresponsive_running_service_is_preserved(self):
        with patch.object(launch, "health", return_value=None), \
                patch.object(launch, "_unit_running", return_value=True), \
                patch.object(launch, "_control") as control, patch.object(launch, "_start") as start:
            self.assertRaises(RuntimeError, launch.ensure_service, launch.desktop_environment())
        control.assert_not_called()
        start.assert_not_called()

    def test_installer_lock_and_unfinished_journal_prevent_launch(self):
        state = Path(self.environment["XDG_STATE_HOME"]) / "button-buddy"
        state.mkdir(parents=True)
        lock_path = state / "install.lock"
        lock_path.touch(mode=0o600)
        with lock_path.open("r+") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(RuntimeError), launch.installation_guard():
                self.fail("An update must exclude a browser launch.")
        (state / "install-transaction.json").write_text("unfinished fixture")
        with self.assertRaises(RuntimeError), launch.installation_guard():
            self.fail("Interrupted installation requires recovery first.")

    def test_browser_open_does_not_wait_for_or_stop_background_work(self):
        opener = Mock()
        opener.wait.side_effect = subprocess.TimeoutExpired("xdg-open", 5)
        with patch.object(launch, "require_user"), patch.object(launch.session, "desktop_problem", return_value=None), \
                patch.object(launch, "available", return_value=True), \
                patch.object(launch, "ensure_service", return_value=self.metadata), \
                patch.object(launch.subprocess, "Popen", return_value=opener) as popen, \
                patch.object(launch, "stop") as stop:
            self.assertEqual(launch.launch(), 0)
        self.assertEqual(popen.call_args.args[0][1], f"http://127.0.0.1:45123/#token={'a' * 43}")
        self.assertTrue(popen.call_args.kwargs["start_new_session"])
        opener.terminate.assert_not_called()
        stop.assert_not_called()

    def test_ambiguous_desktop_is_rejected_before_runtime_or_browser_access(self):
        with patch.object(launch, "require_user"), \
                patch.object(launch.session, "desktop_problem", return_value="More than one local desktop session is open."), \
                patch.object(launch, "ensure_service") as service, patch.object(launch.subprocess, "Popen") as opener:
            with self.assertRaisesRegex(RuntimeError, "More than one local desktop"):
                launch.launch()
        service.assert_not_called()
        opener.assert_not_called()

    def test_inactive_plasma_remote_view_can_launch_without_activating_the_local_desktop(self):
        # An anonymized reproduction of the reported CachyOS/Plasma session layout.
        sessions = ("1 1000 player seat0 882 user tty1 no -\n"
                    "2 1000 player - 935 manager - no -\n"
                    "6 958 plasmalogin - 8831 manager-early - no -\n"
                    "c1 958 plasmalogin seat0 8826 greeter tty2 no -")
        desktop = {"Active": "no", "Remote": "no", "Type": "wayland", "Desktop": "KDE", "Display": "", "State": "online"}
        manager = {"Active": "yes", "Remote": "no", "Type": "unspecified", "Desktop": "", "Display": ""}

        def capture(*args):
            if args == ("loginctl", "list-sessions", "--no-legend", "--no-pager"):
                return sessions
            self.assertEqual(args[:2], ("loginctl", "show-session"))
            self.assertTrue(all(option.startswith("--property=") for option in args[3:]))
            self.assertIn(args[2], ("1", "2"))
            values = desktop if args[2] == "1" else manager
            # Preserve loginctl's literal option values so a comma list returns
            # no fields, exactly as the real command did in this desktop.
            selected = {option.removeprefix("--property=") for option in args[3:]}
            return "\n".join(f"{key}={value}" for key, value in values.items()
                             if key in selected or (not selected and value != ""))

        opener = Mock()
        opener.wait.return_value = 0
        with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "wayland",
                                    "XDG_SESSION_ID": "1", "WAYLAND_DISPLAY": "wayland-1",
                                    "DISPLAY": ":0", "KDE_FULL_SESSION": "true"}), \
                patch.object(launch.os, "getuid", return_value=1000), \
                patch.object(launch.pwd, "getpwuid", return_value=SimpleNamespace(pw_name="player")), \
                patch.object(launch, "require_user"), patch.object(launch.session, "capture", side_effect=capture), \
                patch.object(launch, "available", return_value=True), \
                patch.object(launch, "ensure_service", return_value=self.metadata) as service, \
                patch.object(launch.subprocess, "Popen", return_value=opener) as popen:
            self.assertFalse(launch.session.active_desktop())
            with self.assertRaisesRegex(api.RequestError, "Remote Desktop"):
                api._require_graphical()
            self.assertEqual(launch.launch(), 0)
            self.assertEqual(desktop["Active"], "no")
            service.assert_called_once()
            popen.assert_called_once()

            # Foreground access continues to permit both opening and desktop actions.
            service.reset_mock()
            popen.reset_mock()
            desktop.update(Active="yes", State="active")
            self.assertTrue(launch.session.active_desktop())
            self.assertEqual(launch.launch(), 0)
            service.assert_called_once()
            popen.assert_called_once()

    def test_busy_service_blocks_removal_without_a_shutdown_request(self):
        self.write_metadata()
        with patch.object(launch, "require_user"), \
                patch.object(launch, "health", return_value={"active": 0, "queued": 1}), \
                patch.object(launch, "_control") as control:
            self.assertRaises(RuntimeError, launch.stop)
        control.assert_not_called()

    def test_control_uses_loopback_without_proxy_and_authenticates_every_request(self):
        received = []
        metadata = self.metadata

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                received.append((self.command, self.path, dict(self.headers)))
                body = json.dumps({"api_version": 1, "ok": True, "active": 0, "queued": 0,
                                   **{key: metadata[key] for key in ("version", "build", "root", "environment")}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                received.append((self.command, self.path, dict(self.headers)))
                self.assert_body = self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(409)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *_args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        metadata["port"] = server.server_port
        with patch.dict(os.environ, {"HTTP_PROXY": "http://127.0.0.1:1", "ALL_PROXY": "http://127.0.0.1:1"}):
            self.assertEqual(launch.health(metadata)["active"], 0)
            self.assertFalse(launch._control(metadata, "/api/shutdown", shutdown=True))
        for method, path, headers in received:
            self.assertEqual(headers["Host"], f"127.0.0.1:{server.server_port}")
            self.assertEqual(headers["Authorization"], "Bearer " + metadata["token"])
            self.assertNotIn(metadata["token"], path)
        self.assertEqual([item[:2] for item in received], [("GET", "/api/health"), ("POST", "/api/shutdown")])
