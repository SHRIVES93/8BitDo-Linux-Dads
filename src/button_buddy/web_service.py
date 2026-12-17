"""Private, on-demand browser transport for the existing normal-user API.

The HTTP server never implements hardware actions. Each API invocation runs in
its own bounded process, and one worker serializes mutations. Durable operation
receipts belong to operations.py, so losing a tab never means replaying an
uncertain action. Nothing listens on a LAN address or accepts shell commands.
"""
from collections import OrderedDict
from contextlib import contextmanager
import fcntl
import hashlib
import hmac
from http import HTTPStatus
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import secrets
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from typing import NamedTuple
import uuid

from . import ROOT, VERSION

API_VERSION = 1
MAX_REQUEST = 16384
MAX_RESPONSE = 8 * 1024 * 1024
MAX_MUTATION_RESPONSE = 256 * 1024
MAX_STDERR = 65536
READ_TIMEOUT = 45
MUTATION_TIMEOUT = 600
APPROVAL_ACTIONS = frozenset({"setup_apply", "wake_apply", "dependencies_install"})
MAX_QUEUE = 16
MAX_FINISHED = 128
MAX_SESSIONS = 32
SESSION_SECONDS = 12 * 60 * 60
COOKIE_NAME = "button_buddy_session"
ENVIRONMENT_KEYS = (
    "HOME", "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY",
    "DBUS_SESSION_BUS_ADDRESS", "XDG_SESSION_ID", "XDG_SESSION_TYPE",
    "XDG_CURRENT_DESKTOP", "KDE_SESSION_VERSION", "KDE_FULL_SESSION", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
    "XDG_STATE_HOME", "XDG_RUNTIME_DIR", "XDG_CONFIG_DIRS",
)
SECURITY_HEADERS = (
    ("Content-Security-Policy", "default-src 'self'; script-src 'self'; "
     "style-src 'self'; img-src 'self'; connect-src 'self'; font-src 'self'; "
     "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
    ("Cross-Origin-Resource-Policy", "same-origin"),
    ("Cross-Origin-Opener-Policy", "same-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=(), usb=(), bluetooth=()"),
    ("Cache-Control", "no-store"),
)


class RuntimePaths(NamedTuple):
    directory: Path
    metadata: Path
    lock: Path


def _normal_user():
    if os.geteuid() == 0 or os.geteuid() != os.getuid():
        raise ValueError("Open PudgyPad as your regular desktop user, without sudo.")


def _private_directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077):
        raise ValueError("PudgyPad needs a private runtime directory owned by your desktop user.")


def runtime_paths(create=False):
    """Validate XDG's existing per-login directory; never fall back to /tmp."""
    _normal_user()
    value = os.environ.get("XDG_RUNTIME_DIR", "")
    if not value or not Path(value).is_absolute():
        raise ValueError("A desktop login with XDG_RUNTIME_DIR is required. Open PudgyPad from that desktop.")
    root = Path(value)
    _private_directory(root)
    directory = root / "button-buddy"
    if create:
        directory.mkdir(mode=0o700, exist_ok=True)
    if os.path.lexists(directory):
        _private_directory(directory)
    return RuntimePaths(directory, directory / "service.json", directory / "service.lock")


def environment_identity(environ=None):
    values = os.environ if environ is None else environ
    payload = {key: values.get(key, "") for key in ENVIRONMENT_KEYS}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def build_identity():
    """Detect updates even in an unversioned checkout; no git command is needed."""
    digest = hashlib.sha256()
    paths = [ROOT / name for name in ("VERSION", "BUILD_COMMIT", "requirements-web.txt")]
    paths.extend(sorted((ROOT / "src/button_buddy").glob("*.py")))
    paths.extend(sorted((ROOT / "web/dist").rglob("*")))
    for path in paths:
        if path.is_file():
            digest.update(str(path.relative_to(ROOT)).encode("utf-8") + b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest()


def _private_file(path, create=False):
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC
    if create:
        flags |= os.O_CREAT
    fd = os.open(path, flags, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise ValueError("The browser service runtime files must be private and owned by your user.")
        return fd
    except BaseException:
        os.close(fd)
        raise


@contextmanager
def service_lock(paths):
    fd = _private_file(paths.lock, create=True)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("The local browser service is already running. Open PudgyPad normally.") from None
        yield
    finally:
        os.close(fd)


def write_metadata(paths, value):
    if os.path.lexists(paths.metadata):
        os.close(_private_file(paths.metadata))
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=paths.directory,
                                         prefix=".service-", delete=False) as output:
            name = output.name
            json.dump(value, output, sort_keys=True)
            output.flush()
            os.fsync(output.fileno())
        os.replace(name, paths.metadata)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def _error(code, message):
    return {"api_version": API_VERSION, "ok": False, "error": {"code": code, "message": message}}


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def _invalid_constant(_value):
    raise ValueError("JSON numbers must be finite.")


def _decode(value):
    return json.loads(value, object_pairs_hook=_pairs, parse_constant=_invalid_constant)


def _identifier(value):
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise ValueError("Use a canonical UUID for the operation ID.")
    return value


def _kill(process):
    """Only terminate the process group created for this API invocation."""
    if process.returncode is not None:
        return
    try:
        # Do not reap the leader before stopping its group. A dead leader can
        # still have live descendants holding our pipes, and its unreaped PID
        # keeps the group number from being reused during cleanup.
        os.killpg(process.pid, signal.SIGTERM)
        time.sleep(0.2)
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=2)
    except ProcessLookupError:
        process.wait(timeout=2)


class APIRunner:
    """Bound output, time and concurrency without global stdout redirection."""

    def __init__(self, command=None):
        self.command = command or [sys.executable, "-I", str(ROOT / "bin/8bitdo-linux"), "web-api"]
        self.lock = threading.Lock()
        self.processes = set()
        self.closed = False
        self.cancel = threading.Event()

    def __call__(self, request, mutation=False):
        timeout = MUTATION_TIMEOUT if mutation else READ_TIMEOUT
        if mutation and request.get("action") in APPROVAL_ACTIONS:
            # An administrator prompt or package transaction is not a stalled
            # HTTP request. The one mutation worker bounds concurrency while
            # the existing helper owns its approval/transaction lifetime.
            timeout = None
        process = None
        failure = ("operation_outcome_unknown", "The operation did not return a confirmed result. Check its saved status and the current setup before starting another action.") if mutation else (
            "service_read_failed", "The local service could not finish this check. Refresh the check or reopen PudgyPad.")
        try:
            data = json.dumps(request, ensure_ascii=True, allow_nan=False).encode("utf-8")
            if len(data) > MAX_REQUEST:
                raise ValueError("Request too large.")
            with self.lock:
                if self.closed:
                    return _error("service_stopping", "The local service is stopping. Reopen PudgyPad.")
                process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, start_new_session=True, close_fds=True)
                self.processes.add(process)
            deadline = time.monotonic() + timeout if timeout is not None else None
            output = bytearray()
            errors = 0
            with selectors.DefaultSelector() as selector:
                for pipe, event in ((process.stdin, selectors.EVENT_WRITE),
                                    (process.stdout, selectors.EVENT_READ),
                                    (process.stderr, selectors.EVENT_READ)):
                    os.set_blocking(pipe.fileno(), False)
                    selector.register(pipe, event)
                while selector.get_map():
                    remaining = deadline - time.monotonic() if deadline is not None else 0.5
                    if remaining <= 0 or self.cancel.is_set():
                        raise TimeoutError
                    for key, event in selector.select(min(remaining, 0.5)):
                        if event == selectors.EVENT_WRITE:
                            count = os.write(key.fd, data[:8192])
                            data = data[count:]
                            if not data:
                                selector.unregister(key.fileobj)
                                key.fileobj.close()
                        else:
                            block = os.read(key.fd, 8192)
                            if not block:
                                selector.unregister(key.fileobj)
                                key.fileobj.close()
                            elif key.fileobj is process.stdout:
                                output.extend(block)
                                if len(output) > (MAX_MUTATION_RESPONSE if mutation else MAX_RESPONSE):
                                    raise ValueError("Response too large.")
                            else:
                                errors += len(block)
                                if errors > MAX_STDERR:
                                    raise ValueError("Diagnostic output too large.")
            while True:
                if self.cancel.is_set() or (deadline is not None and time.monotonic() >= deadline):
                    raise TimeoutError
                try:
                    process.wait(timeout=0.2)
                    break
                except subprocess.TimeoutExpired:
                    continue
            result = _decode(output.decode("utf-8"))
            if (not isinstance(result, dict) or result.get("api_version") != API_VERSION
                    or not isinstance(result.get("ok"), bool)
                    or (result["ok"] and "result" not in result)
                    or (not result["ok"] and not isinstance(result.get("error"), dict))):
                raise ValueError("Invalid API response.")
            return result
        except (OSError, ValueError, TypeError, RecursionError, TimeoutError, subprocess.SubprocessError):
            return _error(*failure)
        finally:
            if process is not None:
                _kill(process)
                for pipe in (process.stdin, process.stdout, process.stderr):
                    if pipe is not None:
                        pipe.close()
                with self.lock:
                    self.processes.discard(process)

    def close(self):
        with self.lock:
            self.closed = True
            self.cancel.set()


class MutationQueue:
    """A bounded, single worker; receipts remain in the existing durable store."""

    def __init__(self, runner, current=lambda: True, admit=None):
        if admit is None:
            from .operations import browser_admit
            admit = browser_admit
        self.runner = runner
        self.current = current
        self.admit = admit
        self.condition = threading.Condition()
        self.pending = OrderedDict()
        self.finished = OrderedDict()
        self.stopping = False
        self.worker = threading.Thread(target=self._work, name="button-buddy-actions", daemon=True)
        self.worker.start()

    def counts(self):
        with self.condition:
            states = [item["state"] for item in self.pending.values()]
            return states.count("running"), states.count("queued")

    def submit(self, request):
        operation_id = _identifier(request["parameters"].get("operation_id"))
        fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()
        with self.condition:
            if self.stopping:
                return 503, _error("service_stopping", "The local service is stopping. Reopen PudgyPad.")
            item = self.pending.get(operation_id) or self.finished.get(operation_id)
            if item:
                if item["fingerprint"] != fingerprint:
                    return 409, _error("operation_conflict", "This operation ID belongs to a different request. Review the current setup before choosing a new action.")
                return 202, {"api_version": API_VERSION, "ok": True, "result": {
                    "operation_id": operation_id, "state": item["state"]}}
            if len(self.pending) >= MAX_QUEUE:
                return 429, _error("service_busy", "The action queue is full. Wait for the existing work to finish.")
            canonical = {**request, "parameters": {key: value for key, value in request["parameters"].items() if key != "operation_id"}}
            from .operations import OperationError
            try:
                fresh = self.admit(operation_id, canonical)
            except OperationError as exc:
                return (409 if exc.code == "operation_conflict" else 503), _error(exc.code, str(exc))
            if fresh:
                self.pending[operation_id] = {"state": "queued", "request": request, "fingerprint": fingerprint}
                self.condition.notify()
                return 202, {"api_version": API_VERSION, "ok": True,
                             "result": {"operation_id": operation_id, "state": "queued"}}
        # A saved admission can outlive the service before execution even
        # begins. It is discoverable, but never a license to enqueue it again.
        existing = self.runner({"api_version": API_VERSION, "action": "operation_status", "parameters": {"id": operation_id}})
        if existing.get("ok") is not True:
            return 503, existing
        return 202, {"api_version": API_VERSION, "ok": True, "result": {
            "operation_id": operation_id, "state": existing["result"].get("state", "outcome_unknown")}}

    def status(self, operation_id):
        with self.condition:
            item = self.pending.get(operation_id) or self.finished.get(operation_id)
            if item is None:
                return None
            result = {"operation_id": operation_id, "state": item["state"]}
            if "result" in item:
                result["result"] = item["result"]
            if item["state"] == "outcome_unknown":
                result["error"] = item["result"].get("error", {})
            return {"api_version": API_VERSION, "ok": True, "result": result}

    def _work(self):
        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.stopping or bool(self.pending))
                if self.stopping:
                    return
                operation_id, item = next(iter(self.pending.items()))
                item["state"] = "running"
            try:
                if not self.current():
                    response = _error("service_updated", "PudgyPad was updated. Reopen it before reviewing a new action.")
                else:
                    response = self.runner(item["request"], mutation=True)
            except Exception:
                response = _error("operation_outcome_unknown", "The action ended without a confirmed result. Check the current setup before starting another action.")
            with self.condition:
                code = response.get("error", {}).get("code")
                item["state"] = "outcome_unknown" if code in ("operation_outcome_unknown", "operation_running") else "completed"
                item["result"] = response
                item.pop("request", None)
                self.finished[operation_id] = item
                self.pending.pop(operation_id, None)
                while len(self.finished) > MAX_FINISHED:
                    self.finished.popitem(last=False)
                self.condition.notify_all()

    def stop_if_idle(self):
        with self.condition:
            if self.pending:
                return False
            self.stopping = True
            self.condition.notify_all()
            return True

    def close(self, grace=3):
        self.stop_admission()
        self.worker.join(timeout=grace)

    def stop_admission(self):
        with self.condition:
            self.stopping = True
            self.condition.notify_all()


def static_assets(root=ROOT):
    """Cache an explicit offline allowlist, never resolve request paths on disk."""
    from .controller_catalog import CONTROLLERS
    files = {
        "/": (root / "web/dist/index.html", "text/html; charset=utf-8"),
        "/assets/app.js": (root / "web/dist/assets/app.js", "text/javascript; charset=utf-8"),
        "/assets/app.css": (root / "web/dist/assets/app.css", "text/css; charset=utf-8"),
        "/assets/8bitdo-linux-icon.png": (root / "assets/8bitdo-linux-icon.png", "image/png"),
        "/assets/mascot/dad.png": (root / "assets/mascot/dad.png", "image/png"),
    }
    for name in ("controller", "chords", "menu", "binding"):
        relative = f"assets/steam-{name}.webp"
        if (root / relative).is_file():
            files["/" + relative] = (root / relative, "image/webp")
    for controller in CONTROLLERS:
        for picture in (controller, *controller["colorways"]):
            relative = picture["image"]
            if relative:
                files["/" + relative] = (root / relative, "image/png")
    result = {}
    total = 0
    for url, (path, content_type) in files.items():
        # Installed artwork can deliberately link into the package's /usr/share
        # tree. Only these preselected paths are loaded; URLs never add a path.
        size = path.stat().st_size
        if size > 4 * 1024 * 1024:
            raise ValueError("A bundled browser asset exceeds the supported size.")
        data = path.read_bytes()
        total += len(data)
        if total > 24 * 1024 * 1024:
            raise ValueError("The browser asset bundle exceeds the supported size.")
        result[url] = (data, content_type)
    result["/index.html"] = result["/"]
    result["/favicon.ico"] = result["/assets/8bitdo-linux-icon.png"]
    return result


class Application:
    def __init__(self, *, runner=None, read_actions=None, mutation_actions=None,
                 bookkeeping_actions=None, assets=None, token=None, build=None, current=None, admit=None):
        if read_actions is None or mutation_actions is None:
            from .browser_api import READ_ACTIONS, MUTATION_ACTIONS, BOOKKEEPING_ACTIONS
            read_actions, mutation_actions = READ_ACTIONS, MUTATION_ACTIONS
            bookkeeping_actions = BOOKKEEPING_ACTIONS
        self.runner = runner or APIRunner()
        self.read_actions = frozenset(read_actions)
        self.mutation_actions = frozenset(mutation_actions)
        self.bookkeeping_actions = frozenset(bookkeeping_actions or ())
        self.assets = static_assets() if assets is None else assets
        self.token = token or secrets.token_urlsafe(32)
        self.build = build or build_identity()
        self.current = current or (lambda: hmac.compare_digest(self.build, build_identity()))
        self.sessions = OrderedDict()
        self.session_lock = threading.Lock()
        self.queue = MutationQueue(self.runner, self.current, admit=admit)
        self.stop_requested = threading.Event()
        self.port = 0

    @property
    def host(self):
        return f"127.0.0.1:{self.port}"

    @property
    def origin(self):
        return "http://" + self.host

    def _bearer(self, environ):
        value = environ.get("HTTP_AUTHORIZATION", "")
        expected = "Bearer " + self.token
        return isinstance(value, str) and hmac.compare_digest(value, expected)

    def _session(self, environ):
        cookie = SimpleCookie()
        try:
            cookie.load(environ.get("HTTP_COOKIE", ""))
            value = cookie[COOKIE_NAME].value
            proof = environ.get("HTTP_X_BUTTON_BUDDY_CSRF", "")
        except (KeyError, ValueError):
            return False
        with self.session_lock:
            session = self.sessions.get(value)
            return bool(session and session[0] > time.monotonic()
                        and isinstance(proof, str) and hmac.compare_digest(proof, session[1]))

    def _body(self, environ):
        if environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower() != "application/json":
            raise ValueError("Use application/json.")
        length = environ.get("CONTENT_LENGTH", "")
        if not length.isascii() or not length.isdigit() or not 0 < int(length) <= MAX_REQUEST:
            raise ValueError("Provide a bounded JSON request body.")
        data = environ["wsgi.input"].read(int(length))
        if len(data) != int(length):
            raise ValueError("Incomplete JSON request.")
        value = _decode(data.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Provide a JSON object.")
        # Match the subprocess adapter's canonical-byte limit before accepting
        # a job. Escaping Unicode can make a small wire body substantially larger.
        if len(json.dumps(value, ensure_ascii=True, allow_nan=False).encode("utf-8")) > MAX_REQUEST:
            raise ValueError("The API request exceeds its canonical size limit.")
        return value

    def _dispatch(self, environ):
        method, path = environ.get("REQUEST_METHOD"), environ.get("PATH_INFO", "")
        if (environ.get("HTTP_HOST") != self.host or environ.get("REMOTE_ADDR") != "127.0.0.1"
                or environ.get("HTTP_ORIGIN", self.origin) != self.origin):
            return 403, _error("invalid_origin", "Open PudgyPad from its installed launcher."), []
        if path in ("/api/health", "/api/shutdown"):
            if not self._bearer(environ):
                return 401, _error("authentication_required", "Open PudgyPad from its installed launcher."), []
            if path == "/api/health" and method == "GET":
                active, queued = self.queue.counts()
                return 200, {"ok": True, "api_version": API_VERSION, "version": VERSION,
                             "build": self.build, "active": active, "queued": queued,
                             "root": str(ROOT.resolve()), "environment": environment_identity()}, []
            if path == "/api/shutdown" and method == "POST":
                if self._body(environ) != {}:
                    raise ValueError("The shutdown request must be empty.")
                if not self.queue.stop_if_idle():
                    return 409, _error("service_busy", "Wait for the current action to finish before stopping or updating PudgyPad."), []
                self.stop_requested.set()
                return 200, {"api_version": API_VERSION, "ok": True, "result": {"stopping": True}}, []
            return 405, _error("method_not_allowed", "This method is not available."), []
        if not path.startswith("/api/"):
            if method not in ("GET", "HEAD"):
                return 405, _error("method_not_allowed", "This method is not available."), []
            asset = self.assets.get(path)
            if asset is None:
                return 404, _error("not_found", "This page is not part of PudgyPad."), []
            return 200, asset, []
        if method != "POST":
            return 405, _error("method_not_allowed", "Use the PudgyPad interface."), []
        if (environ.get("HTTP_ORIGIN") != self.origin
                or environ.get("HTTP_X_BUTTON_BUDDY_CLIENT") != "1"):
            return 403, _error("invalid_origin", "Open PudgyPad from its installed launcher."), []
        if path == "/api/session":
            request = self._body(environ)
            token = request.get("token")
            if (set(request) != {"token"} or not isinstance(token, str)
                    or not hmac.compare_digest(token, self.token)):
                return 401, _error("authentication_required", "Reopen PudgyPad from its installed launcher."), []
            cookie = SimpleCookie()
            cookie.load(environ.get("HTTP_COOKIE", ""))
            prior = cookie.get(COOKIE_NAME)
            session_id = prior.value if prior else None
            with self.session_lock:
                now = time.monotonic()
                self.sessions = OrderedDict((key, value) for key, value in self.sessions.items() if value[0] > now)
                if session_id in self.sessions:
                    # Tabs share cookies. Reuse this browser's session so
                    # opening another launcher window does not log out a tab
                    # that is still observing an in-progress action.
                    proof = self.sessions[session_id][1]
                else:
                    session_id, proof = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
                    while len(self.sessions) >= MAX_SESSIONS:
                        self.sessions.popitem(last=False)
                self.sessions[session_id] = (now + SESSION_SECONDS, proof)
            cookie = f"{COOKIE_NAME}={session_id}; HttpOnly; SameSite=Strict; Path=/api; Max-Age={SESSION_SECONDS}"
            return 200, {"ok": True, "csrf_token": proof}, [("Set-Cookie", cookie)]
        if not self._session(environ):
            return 401, _error("authentication_required", "Your local session expired. Reopen PudgyPad from its installed launcher."), []
        if path != "/api/request":
            return 404, _error("not_found", "This API route is not available."), []
        request = self._body(environ)
        if (set(request) != {"api_version", "action", "parameters"}
                or type(request["api_version"]) is not int or request["api_version"] != API_VERSION
                or not isinstance(request["action"], str) or not isinstance(request["parameters"], dict)):
            raise ValueError("Use a versioned PudgyPad API request.")
        action = request["action"]
        if action not in self.read_actions | self.mutation_actions | self.bookkeeping_actions:
            raise ValueError("This action is not supported by this PudgyPad version.")
        if action == "operation_status":
            if set(request["parameters"]) != {"id"}:
                raise ValueError("Provide the saved operation ID.")
            operation_id = _identifier(request["parameters"]["id"])
            local = self.queue.status(operation_id)
            if local is not None and local["result"]["state"] in ("queued", "running"):
                return 200, local, []
            durable = self.runner(request)
            # A child may have committed its receipt and then lost its reply,
            # or another owner may finish after returning operation_running.
            # Terminal transport caches must never hide the durable truth.
            if (local is not None and durable.get("ok") is True
                    and durable.get("result", {}).get("state") == "not_found"):
                return 200, local, []
            return 200, durable, []
        elif action == "operation_ack":
            if set(request["parameters"]) != {"id", "confirm"} or request["parameters"]["confirm"] is not True:
                raise ValueError("Review the operation before acknowledging it.")
            operation_id = _identifier(request["parameters"]["id"])
            with self.queue.condition:
                if operation_id in self.queue.pending:
                    return 409, _error("operation_running", "Wait for this action to finish before acknowledging it."), []
        elif action != "operation_list" and not self.current():
            return 409, _error("service_updated", "PudgyPad was updated. Reopen it before reviewing a new action."), []
        if action in self.mutation_actions:
            status, result = self.queue.submit(request)
            return status, result, []
        result = self.runner(request)
        if action == "operation_list" and result.get("ok") is True:
            for operation in result.get("result", {}).get("operations", []):
                local = self.queue.status(operation.get("operation_id"))
                if local is not None and local["result"]["state"] in ("queued", "running"):
                    operation["state"] = local["result"]["state"]
        return 200, result, []

    def __call__(self, environ, start_response):
        try:
            status, result, extra = self._dispatch(environ)
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
            status, result, extra = 400, _error("invalid_request", "The request could not be validated. Reopen PudgyPad if its interface is out of date."), []
        except Exception:
            # Do not send tracebacks, request bodies, addresses or launch tokens.
            status, result, extra = 503, _error("service_unavailable", "The local service is unavailable. Reopen PudgyPad."), []
        if isinstance(result, tuple):
            body, content_type = result
        else:
            body = json.dumps(result, ensure_ascii=True, allow_nan=False).encode("utf-8")
            content_type = "application/json; charset=utf-8"
        headers = list(SECURITY_HEADERS) + [("Content-Type", content_type), ("Content-Length", str(len(body)))] + extra
        start_response(f"{status} {HTTPStatus(status).phrase}", headers)
        return [] if environ.get("REQUEST_METHOD") == "HEAD" else [body]

    def close(self):
        self.queue.close()
        close = getattr(self.runner, "close", None)
        if close:
            close()
        self.queue.worker.join(timeout=3)

    def request_stop(self):
        self.queue.stop_admission()
        self.stop_requested.set()


def _http_server(app, port=0):
    from .web_dependency import load_waitress
    return load_waitress().create_server(
        app, host="127.0.0.1", port=port, ipv6=False, threads=4,
        connection_limit=32, backlog=16, channel_timeout=30, cleanup_interval=5,
        max_request_header_size=8192, max_request_body_size=MAX_REQUEST,
        inbuf_overflow=MAX_REQUEST, outbuf_high_watermark=2 * 1024 * 1024,
        expose_tracebacks=False, clear_untrusted_proxy_headers=True,
        log_socket_errors=False, ident="", channel_request_lookahead=0,
    )


def main(_args=None):
    _normal_user()
    paths = runtime_paths(create=True)
    with service_lock(paths):
        app = Application()
        server = None
        previous = {}
        try:
            server = _http_server(app)
            app.port = int(server.effective_port)
            write_metadata(paths, {"schema": 1, "pid": os.getpid(), "port": app.port,
                                   "token": app.token, "version": VERSION, "build": app.build,
                                   "root": str(ROOT.resolve()), "environment": environment_identity()})
            for signum in (signal.SIGTERM, signal.SIGINT):
                previous[signum] = signal.signal(signum, lambda _signum, _frame: app.request_stop())
            # Own the loop so a shutdown never relies on raising an exception in
            # a request thread. One short poll also bounds signal response time.
            while not app.stop_requested.is_set():
                server.asyncore.loop(timeout=0.2, map=server._map, count=1, use_poll=True)
            # Flush the idle-shutdown response that set stop_requested. The
            # mutation queue is already closed, so no new action can start.
            drain_until = time.monotonic() + 0.3
            while time.monotonic() < drain_until:
                server.asyncore.loop(timeout=0.05, map=server._map, count=1, use_poll=True)
        finally:
            for signum, handler in previous.items():
                signal.signal(signum, handler)
            app.close()
            if server is not None:
                server.task_dispatcher.shutdown(cancel_pending=True, timeout=3)
                server.asyncore.close_all(server._map)
            # The held service lock makes this metadata ours until cleanup ends.
            try:
                paths.metadata.unlink()
            except FileNotFoundError:
                pass
    return 0
