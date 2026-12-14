"""Exercise the installed browser service under a real systemd user manager.

Run as an ordinary user on a booted Linux host. A private application copy,
runtime directory, settings tree and unique transient unit protect the account's
actual Button Buddy installation. This tests HTTP/service lifetime, not a browser
window, a logind graphical session, polkit prompts or controller hardware.
"""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid


ROOT = Path(__file__).resolve().parents[1]


def require(value, message):
    if not value:
        raise RuntimeError(message)


def wait_for(probe, message, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = probe()
        if result:
            return result
        time.sleep(0.1)
    raise RuntimeError(message)


def http(metadata, path, payload=None, *, cookie=None, proof=None):
    origin = f"http://127.0.0.1:{metadata['port']}"
    headers = {"Origin": origin, "X-Button-Buddy-Client": "1"}
    if cookie:
        headers["Cookie"] = cookie
    if proof:
        headers["X-Button-Buddy-CSRF"] = proof
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    connection = HTTPConnection("127.0.0.1", metadata["port"], timeout=10)
    try:
        connection.request("POST" if payload is not None else "GET", path, body=body, headers=headers)
        response = connection.getresponse()
        content = response.read(1024 * 1024)
        return response.status, dict(response.getheaders()), content
    finally:
        connection.close()


def authenticate(metadata):
    status, headers, raw = http(metadata, "/api/session", {"token": metadata["token"]})
    reply = json.loads(raw)
    require(status == 200 and reply.get("ok") is True, "Local browser authentication failed.")
    cookie = headers.get("Set-Cookie", "").split(";", 1)[0]
    require(bool(cookie) and bool(reply.get("csrf_token")), "Browser session credentials were not issued.")
    return cookie, reply["csrf_token"]


def api(metadata, credentials, action, parameters):
    status, _headers, raw = http(metadata, "/api/request",
        {"api_version": 1, "action": action, "parameters": parameters},
        cookie=credentials[0], proof=credentials[1])
    return status, json.loads(raw)


def stage_app(work):
    # Make expands dollars in variable values. Stage into a plain path, then
    # move the complete installation beneath the deliberate launcher path test.
    with tempfile.TemporaryDirectory(prefix="button-buddy-stage-", dir="/tmp") as temporary:
        staged = Path(temporary) / "installed"
        subprocess.run(["make", "install", "DESTDIR=" + str(staged)], cwd=ROOT,
                       check=True, stdout=subprocess.DEVNULL, timeout=60)
        shutil.move(str(staged), work / "installed")
    return work / "installed/usr/lib/8bitdo-linux"


def main():
    require(sys.platform.startswith("linux") and os.getuid() != 0 and os.geteuid() == os.getuid(),
            "Run this integration check as an ordinary Linux user, without sudo.")
    manager_env = dict(os.environ)
    manager_runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    manager_env["XDG_RUNTIME_DIR"] = manager_runtime
    manager_env["DBUS_SESSION_BUS_ADDRESS"] = os.environ.get("DBUS_SESSION_BUS_ADDRESS") or f"unix:path={manager_runtime}/bus"
    subprocess.run(["systemctl", "--user", "show-environment"], env=manager_env,
                   stdout=subprocess.DEVNULL, check=True, timeout=10)
    unit = "button-buddy-web-test-" + uuid.uuid4().hex + ".service"
    with tempfile.TemporaryDirectory(prefix="button buddy $service ") as temporary:
        work = Path(temporary)
        # Exercise the same staging recipe as native packages. The installed
        # command is then started away from the repository with isolated Python.
        app = stage_app(work)
        home, runtime = work / "home", work / "runtime"
        home.mkdir(mode=0o700)
        runtime.mkdir(mode=0o700)
        # systemctl/systemd-run use XDG_RUNTIME_DIR/systemd/private directly.
        # Expose only the existing manager socket through the private fixture
        # runtime; all Button Buddy metadata still stays in the isolated tree.
        manager_socket = Path(manager_runtime) / "systemd/private"
        require(manager_socket.is_socket(), "The real systemd user manager socket is unavailable.")
        (runtime / "systemd").mkdir(mode=0o700)
        (runtime / "systemd/private").symlink_to(manager_socket)
        os.environ.clear()
        os.environ.update({"HOME": str(home), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                           "XDG_RUNTIME_DIR": str(runtime), "XDG_CONFIG_HOME": str(home / "config"),
                           "XDG_DATA_HOME": str(home / "data"), "XDG_STATE_HOME": str(home / "state"),
                           "DBUS_SESSION_BUS_ADDRESS": manager_env["DBUS_SESSION_BUS_ADDRESS"],
                           "LANG": "C.UTF-8"})
        sys.path.insert(0, str(app / "src"))
        from button_buddy import browser_launch, config, operations

        browser_launch.UNIT = unit
        env = browser_launch.desktop_environment()
        try:
            metadata = browser_launch.ensure_service(env)
            main_pid = subprocess.check_output(["systemctl", "--user", "show", unit,
                                               "--property=MainPID", "--value"], env=env, text=True, timeout=10).strip()
            require(main_pid == str(metadata["pid"]), "Runtime metadata did not identify the real user unit.")
            require(browser_launch.health(metadata) is not None, "The installed service did not answer authenticated health.")
            require(browser_launch.ensure_service(env)["pid"] == metadata["pid"], "An unchanged service was needlessly restarted.")
            status, headers, page = http(metadata, "/")
            require(status == 200 and b"<html" in page.lower(), "The installed browser page was not served.")
            require("Content-Security-Policy" in headers, "The installed HTTP response lost its security headers.")
            # The HTTP client has closed its connection. The service must keep
            # running without a page owning its process lifetime.
            require(browser_launch.health(metadata) is not None, "Closing the HTTP client stopped the background service.")
            credentials = authenticate(metadata)
            operation_id = str(uuid.uuid4())
            _values, revision = config.snapshot()
            version_file = app / "VERSION"
            with config.transaction():
                status, result = api(metadata, credentials, "settings", {
                    "changes": {"RESUME_DELAY": "17"}, "revision": revision, "operation_id": operation_id})
                require(status == 202 and result.get("ok") is True, "The private settings operation was not accepted.")
                wait_for(lambda: (browser_launch.health(metadata) or {}).get("active", 0) > 0,
                         "The operation did not enter the actual service worker.")
                # Queue state becomes running before the worker checks its
                # build. Wait for the child's durable receipt too, so changing
                # VERSION exercises an in-progress callback, not admission.
                wait_for(lambda: (operations.query(operation_id) or {}).get("state") == "running",
                         "The child did not enter durable operation execution.")
                try:
                    browser_launch.stop()
                except RuntimeError as exc:
                    require("still working" in str(exc), "Busy shutdown failed for an unexpected reason.")
                else:
                    raise RuntimeError("A busy service was allowed to stop.")
                version_file.write_text(version_file.read_text().strip() + "+service-test\n")
                require(browser_launch.ensure_service(env)["pid"] == metadata["pid"],
                        "Changing the installed build interrupted a running operation.")

            def completed():
                status, result = api(metadata, credentials, "operation_status", {"id": operation_id})
                require(status == 200 and result.get("ok") is True, "The accepted operation lost its status.")
                record = result["result"]
                return record if record.get("state") == "completed" else None

            record = wait_for(completed, "The private settings operation did not complete after its lock was released.")
            require(record.get("result", {}).get("ok") is True, "The private settings change failed.")
            require(config.load()["RESUME_DELAY"] == "17", "The private settings change was not saved.")

            def idle():
                state = browser_launch.health(metadata)
                return state is not None and not state["active"] and not state["queued"]

            wait_for(idle, "The service worker did not become idle after its durable result was saved.")
            replacement = browser_launch.ensure_service(env)
            require(replacement["pid"] != metadata["pid"] and replacement["build"] != metadata["build"],
                    "An idle changed build did not start a fresh service.")
            credentials = authenticate(replacement)
            status, reply = api(replacement, credentials, "operation_status", {"id": operation_id})
            require(status == 200 and reply.get("result", {}).get("state") == "completed",
                    "The durable operation receipt did not survive the service restart.")
            status, reply = api(replacement, credentials, "operation_list", {})
            require(status == 200 and any(item.get("operation_id") == operation_id
                                         for item in reply.get("result", {}).get("operations", [])),
                    "The restarted service could not discover the accepted operation.")
            status, reply = api(replacement, credentials, "operation_ack", {"id": operation_id, "confirm": True})
            require(status == 200 and reply.get("result", {}).get("acknowledged") is True,
                    "The completed operation could not be acknowledged.")
            status, reply = api(replacement, credentials, "operation_status", {"id": operation_id})
            require(status == 200 and reply.get("result", {}).get("state") == "completed",
                    "Acknowledgement removed the durable operation receipt.")
            browser_launch.stop()
            require(not browser_launch._unit_running(env), "Graceful shutdown left the user unit running.")
            require(browser_launch.read_metadata() is None, "Graceful shutdown left live runtime credentials behind.")
        except BaseException:
            subprocess.run(["journalctl", "--user", "--unit=" + unit, "--no-pager", "--lines=50"],
                           env=manager_env, check=False, timeout=10)
            raise
        finally:
            # A failure may leave only this fixture's worker running. Cleanup
            # targets the random unit, never the user's normal application.
            subprocess.run(["systemctl", "--user", "stop", unit], env=manager_env,
                           check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)
            subprocess.run(["systemctl", "--user", "reset-failed", unit], env=manager_env,
                           check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    print("Installed user service, offline assets, authenticated HTTP, client disconnect, busy preservation,")
    print("idle build restart, receipt discovery/acknowledgement and graceful shutdown passed.")
    print("No browser window, graphical session authorization, reboot/resume or controller hardware was tested.")


if __name__ == "__main__":
    main()
