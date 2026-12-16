"""Check the browser trust boundary and interrupted-process recovery."""
from contextlib import ExitStack
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid

from src.button_buddy import controller_catalog, web_service as web

SUCCESS = {"api_version": 1, "ok": True, "result": {"message": "Done."}}


def request(action="status", **parameters):
    return {"api_version": 1, "action": action, "parameters": parameters}


def invoke(app, path="/api/request", value=None, *, method="POST", headers=None, raw=None):
    data = raw if raw is not None else json.dumps(value if value is not None else {}).encode()
    environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "REMOTE_ADDR": "127.0.0.1",
               "HTTP_HOST": app.host, "HTTP_ORIGIN": app.origin,
               "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(data)),
               "HTTP_X_BUTTON_BUDDY_CLIENT": "1", "wsgi.input": io.BytesIO(data)}
    environ.update(headers or {})
    response = {}

    def start(status, response_headers):
        response["status"] = int(status.split()[0])
        response["headers"] = dict(response_headers)

    body = b"".join(app(environ, start))
    response["body"] = body
    if body and response["headers"]["Content-Type"].startswith("application/json"):
        response["json"] = json.loads(body)
    return response


def authenticate(app):
    reply = invoke(app, "/api/session", {"token": app.token})
    return {"HTTP_COOKIE": reply["headers"]["Set-Cookie"].split(";", 1)[0],
            "HTTP_X_BUTTON_BUDDY_CSRF": reply["json"]["csrf_token"]}


def completed(app, operation_id, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = app.queue.status(operation_id)
        if value and value["result"]["state"] not in ("queued", "running"):
            return value
        with app.queue.condition:
            app.queue.condition.wait(timeout=0.02)
    raise AssertionError("The queued test action did not finish.")


class TransportTests(unittest.TestCase):
    def test_offline_photos_include_every_model_and_the_registered_rare_finish(self):
        assets = web.static_assets()
        for model in controller_catalog.CONTROLLERS:
            with self.subTest(model=model["id"]):
                data, mime = assets["/" + model["image"]]
                self.assertEqual(mime, "image/png")
                self.assertEqual(data, (web.ROOT / model["image"]).read_bytes())
        base = assets["/assets/controllers/ultimate-3-mode.png"]
        rare = assets["/assets/controllers/ultimate-3-mode-rare.png"]
        self.assertEqual(rare[1], "image/png")
        self.assertNotEqual(base[0], rare[0])
        self.assertNotIn("/assets/controllers/manifest.json", assets)

    def app(self, runner=None, **kwargs):
        result = web.Application(
            runner=runner or (lambda _request, mutation=False: SUCCESS),
            read_actions={"status", "operation_status"}, mutation_actions={"change"},
            assets={"/": (b"<html>PudgyPad</html>", "text/html; charset=utf-8")},
            build="test-build", current=kwargs.pop("current", lambda: True),
            admit=kwargs.pop("admit", lambda _id, _request: True), **kwargs)
        result.port = 48911
        self.addCleanup(result.close)
        return result

    def test_actual_http_server_enforces_authentication_and_wire_body_limit(self):
        app = self.app()
        server = web._http_server(app)
        app.port = int(server.effective_port)
        stop = threading.Event()

        def serve():
            while not stop.is_set():
                server.asyncore.loop(timeout=0.05, map=server._map, count=1, use_poll=True)

        thread = threading.Thread(target=serve, daemon=True)
        thread.start()

        def cleanup():
            stop.set()
            thread.join(timeout=1)
            server.task_dispatcher.shutdown(cancel_pending=True, timeout=1)
            server.asyncore.close_all(server._map)

        self.addCleanup(cleanup)

        def wire(path, body=None, headers=None):
            connection = HTTPConnection("127.0.0.1", app.port, timeout=3)
            try:
                connection.request("GET" if body is None else "POST", path, body, headers or {})
                reply = connection.getresponse()
                return reply.status, dict(reply.getheaders()), reply.read()
            finally:
                connection.close()

        self.assertEqual(wire("/")[0], 200)
        headers = {"Origin": app.origin, "X-Button-Buddy-Client": "1", "Content-Type": "application/json"}
        self.assertEqual(wire("/api/request", json.dumps(request()), headers)[0], 401)
        status, reply_headers, body = wire("/api/session", json.dumps({"token": app.token}), headers)
        self.assertEqual(status, 200)
        headers.update({"Cookie": reply_headers["Set-Cookie"].split(";", 1)[0],
                        "X-Button-Buddy-CSRF": json.loads(body)["csrf_token"]})
        status, _headers, body = wire("/api/request", json.dumps(request()), headers)
        self.assertEqual((status, json.loads(body)), (200, SUCCESS))
        self.assertEqual(wire("/api/request", json.dumps(request()), {**headers, "Origin": "https://evil.example"})[0], 403)
        self.assertEqual(wire("/api/request", b"x" * (web.MAX_REQUEST + 1), headers)[0], 413)
        self.assertEqual(server.effective_host, "127.0.0.1")

    def test_session_requires_launch_token_and_cookie_plus_origin_proof(self):
        called = []
        app = self.app(lambda value, mutation=False: called.append(value) or SUCCESS)
        self.assertEqual(invoke(app, value=request())["status"], 401)
        self.assertEqual(invoke(app, "/api/session", {"token": "wrong"})["status"], 401)
        login = invoke(app, "/api/session", {"token": app.token})
        cookie = login["headers"]["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertNotIn(app.token, cookie + login["body"].decode())
        headers = {"HTTP_COOKIE": cookie.split(";", 1)[0]}
        # Localhost cookies are shared across ports. A different local server
        # learning this cookie must still lack the original origin's proof.
        self.assertEqual(invoke(app, value=request(), headers=headers)["status"], 401)
        headers["HTTP_X_BUTTON_BUDDY_CSRF"] = login["json"]["csrf_token"]
        self.assertEqual(invoke(app, value=request(), headers=headers)["json"], SUCCESS)
        self.assertEqual(len(called), 1)

    def test_other_origins_hosts_and_simple_cross_site_requests_never_dispatch(self):
        called = []
        app = self.app(lambda value, mutation=False: called.append(value) or SUCCESS)
        headers = authenticate(app)
        attacks = ({"HTTP_HOST": "evil.example:" + str(app.port)},
                   {"HTTP_HOST": "localhost:" + str(app.port)},
                   {"HTTP_HOST": "127.0.0.1"}, {"REMOTE_ADDR": "192.0.2.1"},
                   {"HTTP_ORIGIN": "https://evil.example"}, {"HTTP_ORIGIN": "null"},
                   {"HTTP_ORIGIN": ""}, {"HTTP_X_BUTTON_BUDDY_CLIENT": ""},
                   {"CONTENT_TYPE": "text/plain"}, {"CONTENT_TYPE": "application/x-www-form-urlencoded"})
        for attack in attacks:
            with self.subTest(attack=attack):
                result = invoke(app, value=request(), headers={**headers, **attack})
                self.assertIn(result["status"], (400, 403))
                self.assertNotIn("Access-Control-Allow-Origin", result["headers"])
        self.assertEqual(invoke(app, method="OPTIONS", headers=headers)["status"], 405)
        self.assertEqual(called, [])

    def test_header_and_json_resource_limits_reject_before_backend(self):
        called = []
        app = self.app(lambda value, mutation=False: called.append(value) or SUCCESS)
        headers = authenticate(app)
        for raw in (b"[]", b'{"api_version":1,"api_version":1}', b'{"x":NaN}',
                    b'{"x":Infinity}', b'{"x":', b'\xff', b"{" + b"x" * web.MAX_REQUEST):
            with self.subTest(raw=raw[:35]):
                self.assertEqual(invoke(app, raw=raw, headers=headers)["status"], 400)
        for length in ("", "-1", "+2", "9" * 5000, str(web.MAX_REQUEST + 1)):
            self.assertEqual(invoke(app, value=request(), headers={**headers, "CONTENT_LENGTH": length})["status"], 400)
        for payload in (request("shell", command="touch /tmp/should-not-exist"),
                        {**request(), "api_version": True}, {**request(), "extra": 1},
                        {**request(), "parameters": []}, request("change"),
                        request("change", operation_id="../../arbitrary")):
            self.assertEqual(invoke(app, value=payload, headers=headers)["status"], 400)
        unicode_body = json.dumps(request("change", operation_id=str(uuid.uuid4()), value="\u4f60" * 3000), ensure_ascii=False).encode()
        self.assertLess(len(unicode_body), web.MAX_REQUEST)
        self.assertEqual(invoke(app, raw=unicode_body, headers=headers)["status"], 400)
        self.assertEqual(called, [])

    def test_static_allowlist_has_no_filesystem_fallback_and_restricts_content(self):
        app = self.app()
        response = invoke(app, "/", method="GET")
        self.assertEqual(response["status"], 200)
        self.assertIn("script-src 'self'", response["headers"]["Content-Security-Policy"])
        self.assertNotIn("unsafe-inline", response["headers"]["Content-Security-Policy"])
        for key, value in (("X-Frame-Options", "DENY"), ("Cache-Control", "no-store"),
                           ("Referrer-Policy", "no-referrer"), ("X-Content-Type-Options", "nosniff")):
            self.assertEqual(response["headers"][key], value)
        for path in ("/../../etc/passwd", "/assets/../VERSION", "/assets/%2e%2e/service.json", "/service.json", "/api", "/missing"):
            self.assertEqual(invoke(app, path, method="GET")["status"], 404)
        head = invoke(app, "/", method="HEAD")
        self.assertEqual(head["body"], b"")
        self.assertEqual(head["headers"]["Content-Length"], response["headers"]["Content-Length"])

    def test_sessions_are_bounded_and_expire(self):
        app = self.app()
        initial = authenticate(app)
        with patch.object(web, "MAX_SESSIONS", 2):
            authenticate(app)
            newest = authenticate(app)
        self.assertEqual(len(app.sessions), 2)
        self.assertEqual(invoke(app, value=request(), headers=initial)["status"], 401)
        self.assertEqual(invoke(app, value=request(), headers=newest)["status"], 200)
        with patch.object(web.time, "monotonic", return_value=time.monotonic() + web.SESSION_SECONDS + 1):
            self.assertEqual(invoke(app, value=request(), headers=newest)["status"], 401)

    def test_new_tab_bootstrap_preserves_other_tabs_session(self):
        app = self.app()
        original = authenticate(app)
        reopened = invoke(app, "/api/session", {"token": app.token}, headers=original)
        self.assertEqual(reopened["json"]["csrf_token"], original["HTTP_X_BUTTON_BUDDY_CSRF"])
        self.assertEqual(reopened["headers"]["Set-Cookie"].split(";", 1)[0], original["HTTP_COOKIE"])
        self.assertEqual(invoke(app, value=request(), headers=original)["status"], 200)

    def test_launcher_health_does_not_expose_token_and_requires_bearer(self):
        app = self.app()
        self.assertEqual(invoke(app, "/api/health", method="GET")["status"], 401)
        headers = {"HTTP_AUTHORIZATION": "Bearer " + app.token, "HTTP_ORIGIN": app.origin}
        result = invoke(app, "/api/health", method="GET", headers=headers)
        self.assertEqual(result["status"], 200)
        self.assertEqual(result["json"]["active"], 0)
        self.assertEqual(result["json"]["queued"], 0)
        self.assertNotIn(app.token, result["body"].decode())
        result = invoke(app, "/api/shutdown", {}, headers=headers)
        self.assertEqual(result["status"], 200)
        self.assertTrue(app.stop_requested.is_set())

    def test_update_requires_relaunch_but_keeps_operation_queries_available(self):
        app = self.app(current=lambda: False)
        headers = authenticate(app)
        self.assertEqual(invoke(app, value=request(), headers=headers)["status"], 409)
        result = invoke(app, value=request("operation_status", id=str(uuid.uuid4())), headers=headers)
        self.assertEqual(result["status"], 200)

    def test_signal_shutdown_closes_admission_before_draining_http(self):
        app = self.app()
        headers = authenticate(app)
        app.request_stop()
        result = invoke(app, value=request("change", operation_id=str(uuid.uuid4())), headers=headers)
        self.assertEqual(result["status"], 503)
        self.assertEqual(result["json"]["error"]["code"], "service_stopping")
        self.assertEqual(app.queue.counts(), (0, 0))

    def test_mutations_are_serialized_reads_continue_and_shutdown_refuses_busy(self):
        started, release = threading.Event(), threading.Event()
        calls = []

        def backend(value, mutation=False):
            calls.append((value["action"], mutation))
            if mutation:
                started.set()
                release.wait(3)
            return SUCCESS

        self.addCleanup(release.set)
        app = self.app(backend)
        headers = authenticate(app)
        first, second = str(uuid.uuid4()), str(uuid.uuid4())
        payload = request("change", operation_id=first, value=1)
        self.assertEqual(invoke(app, value=payload, headers=headers)["status"], 202)
        self.assertTrue(started.wait(1))
        self.assertEqual(invoke(app, value=payload, headers=headers)["status"], 202)
        self.assertEqual(invoke(app, value=request("change", operation_id=first, value=2), headers=headers)["status"], 409)
        self.assertEqual(invoke(app, value=request("change", operation_id=second), headers=headers)["status"], 202)
        self.assertEqual(app.queue.counts(), (1, 1))
        self.assertEqual(invoke(app, value=request(), headers=headers)["json"], SUCCESS)
        bearer = {"HTTP_AUTHORIZATION": "Bearer " + app.token}
        self.assertEqual(invoke(app, "/api/shutdown", {}, headers=bearer)["status"], 409)
        with patch.object(web, "MAX_QUEUE", 2):
            self.assertEqual(invoke(app, value=request("change", operation_id=str(uuid.uuid4())), headers=headers)["status"], 429)
        release.set()
        self.assertEqual(completed(app, second)["result"]["result"], SUCCESS)
        self.assertEqual(calls.count(("change", True)), 2)

    def test_unhandled_backend_failures_never_leak_details(self):
        def fail(_request, mutation=False):
            raise RuntimeError("sensitive-private-address")
        app = self.app(fail)
        result = invoke(app, value=request(), headers=authenticate(app))
        self.assertEqual(result["status"], 503)
        self.assertNotIn(b"sensitive", result["body"])

    def test_terminal_transport_cache_never_hides_later_durable_completion(self):
        operation_id = str(uuid.uuid4())
        record = {"operation_id": operation_id, "state": "running"}

        def backend(value, mutation=False):
            if mutation:
                return web._error("operation_running", "Another owner is still working.")
            return {"api_version": 1, "ok": True, "result": dict(record)}

        app = self.app(backend)
        headers = authenticate(app)
        invoke(app, value=request("change", operation_id=operation_id), headers=headers)
        self.assertEqual(completed(app, operation_id)["result"]["state"], "outcome_unknown")
        check = request("operation_status", id=operation_id)
        self.assertEqual(invoke(app, value=check, headers=headers)["json"]["result"]["state"], "running")
        record.update(state="completed", result=SUCCESS)
        self.assertEqual(invoke(app, value=check, headers=headers)["json"]["result"]["result"], SUCCESS)

    def test_existing_admission_is_discovered_but_never_enqueued_again(self):
        called = []
        operation_id = str(uuid.uuid4())

        def backend(value, mutation=False):
            called.append((value["action"], mutation))
            return {"api_version": 1, "ok": True, "result": {"operation_id": operation_id, "state": "not_found"}}

        app = self.app(backend, admit=lambda _id, _request: False)
        reply = invoke(app, value=request("change", operation_id=operation_id), headers=authenticate(app))
        self.assertEqual(reply["status"], 202)
        self.assertEqual(reply["json"]["result"]["state"], "not_found")
        self.assertEqual(app.queue.counts(), (0, 0))
        self.assertEqual(called, [("operation_status", False)])

    def test_bookkeeping_cannot_acknowledge_an_action_waiting_in_queue(self):
        started, release = threading.Event(), threading.Event()

        def backend(value, mutation=False):
            if mutation:
                started.set()
                release.wait(3)
            return SUCCESS

        self.addCleanup(release.set)
        app = self.app(backend, bookkeeping_actions={"operation_ack"})
        headers = authenticate(app)
        first, second = str(uuid.uuid4()), str(uuid.uuid4())
        invoke(app, value=request("change", operation_id=first), headers=headers)
        self.assertTrue(started.wait(1))
        invoke(app, value=request("change", operation_id=second), headers=headers)
        for operation_id in (first, second):
            reply = invoke(app, value=request("operation_ack", id=operation_id, confirm=True), headers=headers)
            self.assertEqual(reply["status"], 409)
        release.set()
        completed(app, second)
        reply = invoke(app, value=request("operation_ack", id=second, confirm=True), headers=headers)
        self.assertEqual(reply["json"], SUCCESS)
        self.assertEqual(app.queue.counts(), (0, 0))


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, {"XDG_RUNTIME_DIR": str(self.root)}))

    def test_runtime_permissions_singleton_and_private_metadata(self):
        paths = web.runtime_paths(create=True)
        self.assertEqual(paths.directory.stat().st_mode & 0o777, 0o700)
        with web.service_lock(paths):
            with self.assertRaises(ValueError):
                with web.service_lock(paths):
                    pass
            web.write_metadata(paths, {"token": "private"})
            self.assertEqual(paths.metadata.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(paths.metadata.read_text()), {"token": "private"})
        with web.service_lock(paths):
            pass

    def test_runtime_does_not_follow_shared_or_symbolic_paths(self):
        self.root.chmod(0o755)
        with self.assertRaises(ValueError):
            web.runtime_paths(create=True)
        self.root.chmod(0o700)
        (self.root / "button-buddy").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            web.runtime_paths(create=True)
        (self.root / "button-buddy").unlink()
        paths = web.runtime_paths(create=True)
        victim = self.root / "victim"
        victim.write_text("untouched")
        paths.metadata.symlink_to(victim)
        with self.assertRaises(OSError):
            web.write_metadata(paths, {"token": "secret"})
        self.assertEqual(victim.read_text(), "untouched")

    def test_root_missing_and_relative_runtime_are_refused(self):
        with patch.object(web.os, "geteuid", return_value=0):
            with self.assertRaises(ValueError):
                web.runtime_paths()
        for value in ("", "relative"):
            with patch.dict(os.environ, {"XDG_RUNTIME_DIR": value}), self.assertRaises(ValueError):
                web.runtime_paths(create=True)

    def test_build_changes_with_backend_and_frontend_even_without_git(self):
        (self.root / "src/button_buddy").mkdir(parents=True)
        (self.root / "web/dist/assets").mkdir(parents=True)
        code = self.root / "src/button_buddy/api.py"
        script = self.root / "web/dist/assets/app.js"
        code.write_text("first")
        script.write_text("first")
        with patch.object(web, "ROOT", self.root):
            first = web.build_identity()
            code.write_text("second")
            second = web.build_identity()
            script.write_text("second")
            third = web.build_identity()
        self.assertEqual(len({first, second, third}), 3)
        self.assertEqual(web.environment_identity({"DISPLAY": ":1"}), web.environment_identity({"DISPLAY": ":1", "UNRELATED": "private"}))
        self.assertNotEqual(web.environment_identity({"DISPLAY": ":1"}), web.environment_identity({"DISPLAY": ":2"}))
        self.assertNotEqual(web.environment_identity({"KDE_SESSION_VERSION": "5"}),
                            web.environment_identity({"KDE_SESSION_VERSION": "6"}))


class ProcessTests(unittest.TestCase):
    def runner(self, source):
        result = web.APIRunner([sys.executable, "-c", source])
        self.addCleanup(result.close)
        return result

    def test_real_child_isolated_json_and_bounded_output(self):
        code = "import sys,json; r=json.load(sys.stdin); print(json.dumps({'api_version':1,'ok':True,'result':r}))"
        result = self.runner(code)(request())
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"], request())
        for source, limit in (("import sys; sys.stdout.write('x'*10000)", "MAX_RESPONSE"),
                              ("import sys; sys.stderr.write('x'*10000)", "MAX_STDERR")):
            with patch.object(web, limit, 1024):
                self.assertEqual(self.runner(source)(request())["error"]["code"], "service_read_failed")

    def test_timeout_terminates_owned_child_and_reports_unknown_for_mutation(self):
        runner = self.runner("import sys,time; sys.stdin.read(); time.sleep(10)")
        before = time.monotonic()
        with patch.object(web, "MUTATION_TIMEOUT", 0.15):
            result = runner(request("change", operation_id=str(uuid.uuid4())), mutation=True)
        self.assertEqual(result["error"]["code"], "operation_outcome_unknown")
        self.assertLess(time.monotonic() - before, 3)
        self.assertFalse(runner.processes)

    def test_timeout_stops_descendant_even_when_leader_has_already_exited(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "should-not-run"
            child = f"import time; time.sleep(1); open({str(marker)!r},'w').write('leaked')"
            source = f"import subprocess,sys; subprocess.Popen([sys.executable,'-c',{child!r}]); sys.exit(0)"
            runner = self.runner(source)
            with patch.object(web, "READ_TIMEOUT", 0.1):
                result = runner(request())
            self.assertFalse(result["ok"])
            time.sleep(1.1)
            self.assertFalse(marker.exists(), "an orphan descendant escaped its invocation's timeout")

    def test_approval_wait_is_not_killed_by_generic_mutation_timeout(self):
        source = "import sys,time,json; sys.stdin.read(); time.sleep(.15); print(json.dumps(" + repr(SUCCESS) + "))"
        with patch.object(web, "MUTATION_TIMEOUT", 0.01):
            result = self.runner(source)(request("dependencies_install"), mutation=True)
        self.assertEqual(result, SUCCESS)

    def test_service_shutdown_cancels_a_waiting_approval_and_reaps_its_process(self):
        runner = self.runner("import sys,time; sys.stdin.read(); time.sleep(60)")
        result = []
        thread = threading.Thread(target=lambda: result.append(runner(request("wake_apply"), mutation=True)))
        thread.start()
        until = time.monotonic() + 2
        while not runner.processes and time.monotonic() < until:
            time.sleep(0.01)
        runner.close()
        thread.join(timeout=3)
        self.assertFalse(thread.is_alive())
        self.assertFalse(runner.processes)
        self.assertEqual(result[0]["error"]["code"], "operation_outcome_unknown")

    def test_malformed_or_private_child_output_is_not_returned(self):
        for source in ("print('private traceback')", "print('[]')", "print('{\"api_version\":1,\"ok\":true}')"):
            result = self.runner(source)(request())
            self.assertFalse(result["ok"])
            self.assertNotIn("private", json.dumps(result))

    def test_restarted_transport_recovers_receipts_and_never_repeats_effect(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            effects = root / "effects"
            source = f"""
import json,sys,os
from pathlib import Path
sys.path.insert(0,{str(web.ROOT / 'src')!r})
from button_buddy import config,operations
config.CONFIG=Path({str(root / 'prefs/config')!r})
r=json.load(sys.stdin)
p=r['parameters']
if r['action']=='operation_status':
    result=operations.query(p['id']) or {{'operation_id':p['id'],'state':'not_found'}}
    print(json.dumps({{'api_version':1,'ok':True,'result':result}}))
else:
    canonical={{**r,'parameters':{{k:v for k,v in p.items() if k!='operation_id'}}}}
    def apply():
        with open({str(effects)!r},'a') as f:
            f.write('effect\\n'); f.flush(); os.fsync(f.fileno())
        if p.get('crash'): os._exit(19)
        return {SUCCESS!r}
    receipt=operations.execute(p['operation_id'],canonical,apply)
    response=receipt.get('result') or {{'api_version':1,'ok':False,'error':receipt.get('error',{{'code':'operation_outcome_unknown'}})}}
    print(json.dumps(response))
"""
            runner = self.runner(source)
            for crash in (False, True):
                operation_id = str(uuid.uuid4())
                payload = request("change", operation_id=operation_id, crash=crash)
                first = web.MutationQueue(runner, admit=lambda _id, _request: True)
                first.submit(payload)
                deadline = time.monotonic() + 5
                with first.condition:
                    first.condition.wait_for(lambda: not first.pending, timeout=max(0, deadline - time.monotonic()))
                self.assertFalse(first.pending)
                first.close()
                before = effects.read_text()
                recovered = runner(request("operation_status", id=operation_id))["result"]
                self.assertEqual(recovered["state"], "outcome_unknown" if crash else "completed")
                # A deliberate repeated request with the saved ID remains a
                # receipt lookup, including after the effect ran and child died.
                runner(payload, mutation=True)
                self.assertEqual(effects.read_text(), before)


if __name__ == "__main__":
    unittest.main()
