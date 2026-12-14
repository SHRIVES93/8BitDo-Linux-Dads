"""Decky client for the installed, per-user Button Buddy application.

Decky runs plugins without the ``root`` flag as its host user. Resolve that
identity from the OS, then use the same user's systemd environment; never
inherit the loader's Python, display, or configuration environment blindly.
This module intentionally has no controller listeners or service lifecycle.
"""
import asyncio
import json
import os
from pathlib import Path
import pwd
import shlex
import signal
import stat


API_VERSION = 1
TIMEOUT = 135
STOP_GRACE = 20
REAP_GRACE = 2
MAX_REQUEST = 16 * 1024
MAX_OUTPUT = 128 * 1024
ACTIONS = frozenset({"status", "settings", "refresh_display", "listener",
                     "receiver", "startup", "open_desktop", "operation_status"})
SESSION_KEYS = frozenset({"DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY",
                          "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE",
                          "KDE_SESSION_VERSION", "XDG_CONFIG_HOME",
                          "XDG_DATA_HOME", "XDG_STATE_HOME"})


class BridgeError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def failure(code, message):
    return {"api_version": API_VERSION, "ok": False,
            "error": {"code": code, "message": message}}


def user_environment():
    """Start with the actual unprivileged account and a private user bus."""
    uid = os.geteuid()
    if uid == 0:
        raise BridgeError("wrong_user", "Run the Button Buddy plugin without Decky's root flag.")
    user = pwd.getpwuid(uid)
    home = Path(user.pw_dir)
    if (not home.is_absolute() or
            os.environ.get("DECKY_USER", user.pw_name) != user.pw_name or
            Path(os.environ.get("DECKY_USER_HOME", str(home))) != home):
        raise BridgeError("wrong_user", "Decky and Button Buddy must run as the same desktop user.")
    runtime = Path("/run/user") / str(uid)
    try:
        info = runtime.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != uid or info.st_mode & 0o077:
            raise OSError("User runtime directory is not private")
    except OSError as exc:
        raise BridgeError("session_unavailable", "Sign in to your Linux desktop before opening Button Buddy.") from exc
    return {
        "HOME": str(home), "USER": user.pw_name, "LOGNAME": user.pw_name,
        "PATH": f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin",
        "XDG_RUNTIME_DIR": str(runtime),
        "DBUS_SESSION_BUS_ADDRESS": f"unix:path={runtime}/bus",
        "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1",
    }


def installed_command(environment):
    """Recognize home and native installations, never a caller-supplied path."""
    for directory in (Path(environment["HOME"]) / ".local/bin",
                      Path("/usr/local/bin"), Path("/usr/bin")):
        for name in ("button-buddy", "8bitdo-linux"):
            candidate = directory / name
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    raise BridgeError("core_missing", "Install or update the Button Buddy desktop application first, then check again.")


def session_environment(environment, output):
    """Read systemd's shell-quoted values as data, with no shell execution."""
    environment = dict(environment)
    for line in output.decode("utf-8", "replace").splitlines():
        key, separator, raw = line.partition("=")
        if not separator or key not in SESSION_KEYS or len(raw) > 4096:
            continue
        try:
            values = shlex.split(raw)
        except ValueError:
            continue
        if len(values) != 1 or "\0" in values[0]:
            continue
        value = values[0]
        if key in {"XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME"} and not Path(value).is_absolute():
            continue
        environment[key] = value
    return environment


async def _read_limited(stream):
    chunks = []
    size = 0
    while True:
        chunk = await stream.read(min(16384, MAX_OUTPUT + 1 - size))
        if not chunk:
            return b"".join(chunks)
        size += len(chunk)
        if size > MAX_OUTPUT:
            raise BridgeError("response_too_large", "Button Buddy returned too much output. Check the desktop app for details.")
        chunks.append(chunk)


async def _write_input(stream, data):
    try:
        if data:
            stream.write(data)
            await stream.drain()
    except (BrokenPipeError, ConnectionResetError):
        # Older cores can exit at argument parsing before consuming stdin.
        pass
    finally:
        stream.close()


async def _stop(process):
    async def discard(stream):
        while await stream.read(16384):
            pass

    def signal_group(kind):
        # The group can outlive its leader while descendants still own pipes.
        try:
            os.killpg(process.pid, kind)
        except ProcessLookupError:
            pass

    tasks = [asyncio.create_task(discard(process.stdout)),
             asyncio.create_task(discard(process.stderr)),
             asyncio.create_task(process.wait())]
    stopped = asyncio.gather(*tasks, return_exceptions=True)
    try:
        # Give the core's finally blocks a chance to restore display power.
        signal_group(signal.SIGINT)
        # A DPMS request can need multiple bounded KScreen calls to restore power.
        await asyncio.wait_for(asyncio.shield(stopped), timeout=STOP_GRACE)
    except asyncio.TimeoutError:
        pass
    finally:
        # Kill any remaining member of this request's group, even if the direct
        # child exited first. A desktop launched by systemd owns a separate group.
        signal_group(signal.SIGKILL)
        try:
            await asyncio.wait_for(asyncio.shield(stopped), timeout=REAP_GRACE)
        except asyncio.TimeoutError:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await stopped


async def execute(argv, environment, data=b"", timeout=TIMEOUT):
    """Bound both streams and elapsed time; never invoke a shell or retry."""
    process = await asyncio.create_subprocess_exec(
        *argv, env=environment, cwd=environment["HOME"],
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, limit=32768, start_new_session=True)
    tasks = [asyncio.create_task(_read_limited(process.stdout)),
             asyncio.create_task(_read_limited(process.stderr)),
             asyncio.create_task(_write_input(process.stdin, data)),
             asyncio.create_task(process.wait())]
    completed = False
    try:
        stdout, stderr, _, returncode = await asyncio.wait_for(
            asyncio.gather(*tasks), timeout=timeout)
        completed = True
        return returncode, stdout, stderr
    except asyncio.TimeoutError as exc:
        raise BridgeError("timeout", "Button Buddy did not finish in time. Check its status before trying the action again.") from exc
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if not completed:
            await _stop(process)


def response(returncode, stdout, stderr):
    try:
        value = json.loads(stdout)
    except (ValueError, UnicodeError) as exc:
        if returncode == 2 and (b"invalid choice" in stderr or b"unrecognized arguments" in stderr):
            raise BridgeError("incompatible_core", "Update the Button Buddy desktop application to a version with Decky support.") from exc
        raise BridgeError("invalid_response", "Button Buddy returned an unreadable response. Check the desktop app and update both components.") from exc
    if not isinstance(value, dict) or type(value.get("api_version")) is not int or value["api_version"] != API_VERSION:
        raise BridgeError("incompatible_core", "The plugin and Button Buddy API versions differ. Update both components.")
    if type(value.get("ok")) is not bool:
        raise BridgeError("invalid_response", "Button Buddy returned an invalid response.")
    if value["ok"]:
        if returncode != 0 or not isinstance(value.get("result"), dict):
            raise BridgeError("invalid_response", "Button Buddy could not complete the action.")
    else:
        error = value.get("error")
        if not isinstance(error, dict) or not all(isinstance(error.get(key), str) for key in ("code", "message")):
            raise BridgeError("invalid_response", "Button Buddy returned an invalid error response.")
    return value


class Plugin:
    def __init__(self):
        self._mutation_lock = asyncio.Lock()

    async def _request(self, data):
        environment = user_environment()
        command = installed_command(environment)
        code, output, _ = await execute(
            ["/usr/bin/systemctl", "--user", "show-environment"], environment, timeout=5)
        if code:
            raise BridgeError("session_unavailable", "The desktop user service manager is unavailable. Sign in to KDE and try again.")
        environment = session_environment(environment, output)
        result = await execute([command, "api"], environment, data)
        return response(*result)

    async def request(self, action, parameters=None):
        """The only RPC: send a fixed protocol to an installed local core."""
        if not isinstance(action, str) or action not in ACTIONS:
            return failure("invalid_action", "That Button Buddy action is unavailable.")
        if parameters is None:
            parameters = {}
        if not isinstance(parameters, dict):
            return failure("invalid_request", "Action parameters must be an object.")
        try:
            data = json.dumps({"api_version": API_VERSION, "action": action,
                               "parameters": parameters}, allow_nan=False).encode("utf-8")
        except (ValueError, TypeError, RecursionError):
            return failure("invalid_request", "Action parameters must contain valid JSON values.")
        if len(data) > MAX_REQUEST:
            return failure("invalid_request", "Action parameters are too large.")
        try:
            if action in {"status", "operation_status"}:
                return await self._request(data)
            async with self._mutation_lock:
                return await self._request(data)
        except BridgeError as exc:
            return failure(exc.code, str(exc))
        except (OSError, KeyError):
            return failure("core_unavailable", "Could not run Button Buddy in your desktop session. Check the desktop installation.")

    async def _main(self):
        pass

    async def _unload(self):
        # The installed user's services remain independent of this panel.
        pass

    async def _uninstall(self):
        pass
