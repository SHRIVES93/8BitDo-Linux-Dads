"""Open the local browser app and keep its user service independent of the tab."""
from contextlib import contextmanager
import fcntl
import http.client
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess
import sys
import time

from . import ROOT, session

UNIT = "button-buddy-web.service"
SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin:/usr/games"
ENVIRONMENT = ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_CURRENT_DESKTOP",
               "KDE_SESSION_VERSION", "KDE_FULL_SESSION",
               "XDG_SESSION_TYPE", "XDG_SESSION_ID", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS",
               "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME",
               "XDG_DATA_DIRS", "LANG", "LANGUAGE", "LC_ALL")
MAX_METADATA = 8192
START_TIMEOUT = 15


def runtime():
    from . import web_service
    return web_service


def require_user():
    if os.geteuid() == 0 or os.getuid() != os.geteuid():
        raise RuntimeError("Open Button Buddy as your regular desktop user.")


def desktop_environment():
    """Do not forward shell hooks, Python paths, browser commands or proxies."""
    user = pwd.getpwuid(os.getuid())
    env = {"HOME": str(Path.home()), "USER": user.pw_name, "LOGNAME": user.pw_name,
           "PATH": SYSTEM_PATH}
    for key in ENVIRONMENT:
        value = os.environ.get(key)
        if value:
            env[key] = value
    for key, value in env.items():
        if len(value) > 4096 or any(character in value for character in "\0\r\n"):
            raise RuntimeError("The desktop environment is invalid. Sign out and back in before opening Button Buddy.")
        if key in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
                   "XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "XAUTHORITY") and not Path(value).is_absolute():
            raise RuntimeError("Desktop paths must be absolute. Sign out and back in before opening Button Buddy.")
    return env


def available():
    return (all(shutil.which(name, path=SYSTEM_PATH) for name in ("systemd-run", "systemctl", "xdg-open", "env"))
            and (ROOT / "web/dist/index.html").is_file())


def _private_fd(path, flags):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_nlink != 1 or info.st_mode & 0o077):
        os.close(fd)
        raise RuntimeError("The browser runtime file is not private. Sign out and back in before retrying.")
    return fd


@contextmanager
def launch_lock():
    directory = runtime().runtime_paths(create=True).directory
    fd = _private_fd(directory / "launch.lock", os.O_CREAT | os.O_RDWR)
    try:
        deadline = time.monotonic() + START_TIMEOUT
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise RuntimeError("Button Buddy is already opening. Wait a moment and try again.")
                time.sleep(0.1)
        yield
    finally:
        os.close(fd)


@contextmanager
def installation_guard():
    """Share the existing installer lock, without changing its recovery format."""
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    try:
        fd = _private_fd(base / "button-buddy/install.lock", os.O_RDONLY)
    except FileNotFoundError:
        yield
        return
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Button Buddy is being installed or removed. Let that finish before opening the app.") from exc
        if (base / "button-buddy/install-transaction.json").exists():
            raise RuntimeError("Finish the interrupted home installation with ./install.sh --recover before opening the app.")
        yield
    finally:
        os.close(fd)


def read_metadata():
    try:
        path = runtime().runtime_paths(create=False).metadata
        fd = _private_fd(path, os.O_RDONLY)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as source:
        raw = source.read(MAX_METADATA + 1)
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise RuntimeError("The browser runtime metadata is invalid. Sign out and back in before retrying.") from exc
    if (len(raw) > MAX_METADATA or not isinstance(data, dict)
            or type(data.get("schema")) is not int or data["schema"] != 1
            or type(data.get("pid")) is not int or data["pid"] < 2
            or type(data.get("port")) is not int or not 1 <= data["port"] <= 65535
            or not isinstance(data.get("token"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", data["token"])
            or any(not isinstance(data.get(key), str) or not data[key] or len(data[key]) > 4096
                   for key in ("version", "build", "root", "environment"))):
        raise RuntimeError("The browser runtime metadata is invalid. Sign out and back in before retrying.")
    return data


def _control(metadata, path, *, shutdown=False):
    connection = http.client.HTTPConnection("127.0.0.1", metadata["port"], timeout=2)
    headers = {"Authorization": "Bearer " + metadata["token"], "Host": f"127.0.0.1:{metadata['port']}"}
    if shutdown:
        headers["Content-Type"] = "application/json"
    try:
        connection.request("POST" if shutdown else "GET", path, body=b"{}" if shutdown else None, headers=headers)
        response = connection.getresponse()
        body = response.read(MAX_METADATA + 1)
        if shutdown and response.status == 409:
            return False
        if response.status != 200 or len(body) > MAX_METADATA:
            return None
        data = json.loads(body)
        if not isinstance(data, dict) or data.get("ok") is not True:
            return None
        if shutdown:
            return True
        if (type(data.get("api_version")) is not int or data["api_version"] != 1
                or any(type(data.get(key)) is not int or not 0 <= data[key] <= 1024 for key in ("active", "queued"))
                or any(data.get(key) != metadata[key] for key in ("build", "version", "root", "environment"))):
            return None
        return data
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        connection.close()


def health(metadata):
    return _control(metadata, "/api/health") if metadata is not None else None


def _unit_running(env):
    result = subprocess.run([shutil.which("systemctl", path=SYSTEM_PATH) or "/usr/bin/systemctl", "--user", "show", UNIT,
                             "--property=ActiveState", "--value"], env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, errors="replace", timeout=5)
    if result.returncode not in (0, 4):
        raise RuntimeError("The systemd user manager is unavailable. Sign in to your desktop and try again.")
    return result.stdout.strip() not in ("", "inactive", "failed")


def _wait_stopped(metadata, env):
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        if health(metadata) is None and not _unit_running(env):
            return
        time.sleep(0.1)
    raise RuntimeError("The browser service is still shutting down. Wait a moment and reopen the app; no process was forced to stop.")


def transient_command(env, *arguments, unit=None):
    command = [shutil.which("systemd-run", path=SYSTEM_PATH) or "/usr/bin/systemd-run", "--user", "--quiet", "--collect",
               "--property=Type=exec", "--property=UMask=0077",
               "--property=TimeoutStopSec=30s",
               "--property=UnsetEnvironment=LD_PRELOAD LD_LIBRARY_PATH PYTHONPATH PYTHONHOME BROWSER "
               "http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY"]
    if unit is not None:
        command.append("--unit=" + unit)
    # The manager inherits its own environment. env -i clears it before Python
    # starts; only this reviewed snapshot reaches the server and its workers.
    child = [shutil.which("env", path=SYSTEM_PATH) or "/usr/bin/env", "-i",
             *(key + "=" + value for key, value in sorted(env.items())),
             sys.executable, "-I", str(ROOT / "bin/8bitdo-linux"), *arguments]
    # systemd-run expands dollars even without a shell. Doubling them supports
    # older supported systemd releases without --expand-environment=no (254+).
    command.extend(["--", *(word.replace("$", "$$") for word in child)])
    return command


def _start(env):
    result = subprocess.run(transient_command(env, "web-service", unit=UNIT), env=env,
                            stdin=subprocess.DEVNULL, capture_output=True,
                            text=True, errors="replace", timeout=START_TIMEOUT)
    if result.returncode:
        raise RuntimeError("Could not start the browser service. Check journalctl --user -u button-buddy-web.service -b.")


def ensure_service(env):
    service = runtime()
    expected = {"build": service.build_identity(), "root": str(ROOT.resolve()),
                "environment": service.environment_identity(env)}
    metadata = read_metadata()
    state = health(metadata)
    if state is not None:
        if all(metadata[key] == value for key, value in expected.items()):
            return metadata
        if state["active"] or state["queued"]:
            if metadata["environment"] != expected["environment"]:
                raise RuntimeError("The app is finishing work in the previous desktop session. Let it finish before switching sessions.")
            print("Button Buddy is finishing an operation with the previous build. Reopen the app after it finishes to load the update.")
            return metadata
        stopped = _control(metadata, "/api/shutdown", shutdown=True)
        if stopped is False:
            print("An operation started before the update could open. Reopen the app after it finishes to load the update.")
            return metadata
        if stopped is not True:
            raise RuntimeError("The running browser service could not confirm an idle shutdown. Let any work finish and try again.")
        _wait_stopped(metadata, env)
    elif _unit_running(env):
        raise RuntimeError("The browser service is running but not ready. Wait a moment and reopen the app; check its journal if this continues.")
    _start(env)
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        metadata = read_metadata()
        if health(metadata) is not None and all(metadata[key] == value for key, value in expected.items()):
            return metadata
        time.sleep(0.1)
    raise RuntimeError("The browser service did not become ready. Check journalctl --user -u button-buddy-web.service -b.")


def launch(args=None):
    require_user()
    if not session.active_desktop():
        raise RuntimeError("Use one active local desktop session. Sign back in if the desktop environment has changed.")
    if not available():
        raise RuntimeError("The browser app is unavailable. Reinstall an intact release and run button-buddy deps --features gui --apply.")
    env = desktop_environment()
    with installation_guard(), launch_lock():
        metadata = ensure_service(env)
        url = f"http://127.0.0.1:{metadata['port']}/#token={metadata['token']}"
        opener = subprocess.Popen([shutil.which("xdg-open", path=SYSTEM_PATH), url], env=env,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            result = opener.wait(timeout=5)
        except subprocess.TimeoutExpired:
            result = 0  # Some desktop openers live until their browser exits.
        if result:
            raise RuntimeError("Your desktop could not open its web browser. Set a default HTTP browser in desktop settings and reopen Button Buddy.")
    return 0


def stop(args=None):
    """Stop only an authenticated idle service; never cancel work for removal."""
    require_user()
    env = desktop_environment()
    if not env.get("XDG_RUNTIME_DIR"):
        if not _unit_running(env):
            return 0
        raise RuntimeError("Use a terminal in the desktop session to stop the running browser app.")
    with launch_lock():
        metadata = read_metadata()
        if metadata is None:
            if _unit_running(env):
                raise RuntimeError("The browser service is running without readable metadata. Wait for it to become ready before removal.")
            return 0
        state = health(metadata)
        if state is None:
            if _unit_running(env):
                raise RuntimeError("The browser service cannot confirm that work has finished. Check its journal before updating or removing the app.")
            return 0
        if state["active"] or state["queued"]:
            raise RuntimeError("Button Buddy is still working. Let the operation finish, then retry the update or removal.")
        stopped = _control(metadata, "/api/shutdown", shutdown=True)
        if stopped is False:
            raise RuntimeError("Button Buddy is still working. Let the operation finish, then retry the update or removal.")
        if stopped is not True:
            raise RuntimeError("The browser service did not confirm an idle shutdown. Wait a moment and retry.")
        _wait_stopped(metadata, env)
    return 0
