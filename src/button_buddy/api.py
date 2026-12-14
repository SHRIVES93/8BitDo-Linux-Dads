"""Versioned, local JSON interface for optional user-session companions."""
from contextlib import redirect_stdout
import json
import os
import re
import shutil
import subprocess
import sys

from . import ROOT, VERSION, config, display, doctor, operations, reconnect, session, startup

API_VERSION = 1
MAX_REQUEST = 16384
EDITABLE_SETTINGS = {"OPEN_STEAM_BIG_PICTURE", "START_STEAM", "RESUME_DELAY"}
ACTIONS = {"status", "settings", "refresh_display", "listener", "receiver", "startup", "open_desktop", "operation_status"}


class RequestError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _keys(parameters, required, optional=()):
    if not set(required) <= set(parameters) or set(parameters) - set(required) - set(optional):
        raise RequestError("invalid_request", "Unexpected or missing action parameters.")


def _boolean(parameters, name):
    if type(parameters.get(name)) is not bool:
        raise RequestError("invalid_request", f"{name} must be true or false.")
    return parameters[name]


def _confirm(parameters):
    if parameters.get("confirm") is not True:
        raise RequestError("confirmation_required", "Confirm this action before continuing.")


def _graphical():
    return session.active_desktop()


def _require_graphical(*, require_active=True):
    problem = session.desktop_problem(require_active=require_active)
    if problem is not None:
        raise RequestError("session_unavailable", problem)


def _display_available():
    return (doctor._desktop() == "Plasma" and bool(os.getenv("WAYLAND_DISPLAY"))
            and bool(shutil.which("kscreen-doctor")))


def _desktop_available():
    # A dedicated gamescope session needs a deliberate Switch to Desktop first.
    from . import browser_launch
    return doctor._desktop() != "other" and browser_launch.available()


def _service_state(state):
    state = state or {}
    if state.get("LoadState") == "not-found":
        current = "missing"
    else:
        current = state.get("ActiveState", "unknown")
        if current not in {"active", "inactive", "failed", "activating", "deactivating", "reloading"}:
            current = "unknown"
    return {"active": current == "active", "enabled": state.get("UnitFileState") == "enabled",
            "state": current, "reason": {"missing": "unit_missing", "unknown": "manager_unavailable",
                                           "failed": "unit_failed"}.get(current),
            "enablement_known": state.get("UnitFileState") in {
                "enabled", "disabled", "static", "indirect", "masked", "enabled-runtime", "linked", "linked-runtime"}}


def status():
    # A broken component must not hide the recovery view. Empty settings are
    # deliberately NOT defaults: clients cannot save or apply an unreadable file.
    warnings, health = [], {}
    try:
        values, revision = config.snapshot()
        health["settings"] = {"state": "available", "reason": None}
    except (OSError, ValueError) as exc:
        values, revision = {}, ""
        health["settings"] = {"state": "unavailable", "reason": "settings_unreadable"}
        warnings.append("Settings could not be read. Your file was preserved; repair it before applying preferences.")
    units = {}
    for name in (session.UNIT, reconnect.UNIT):
        try:
            units[name] = session.unit_state(name)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            units[name] = {}
    try:
        report = doctor.report(include_decky=False, user_units=units)
        health["diagnostics"] = {"state": "available", "reason": None}
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        report = {"schema": 1, "version": VERSION, "distribution": "unknown", "desktop": "unknown",
                  "session": "unknown", "usb": None, "guidance": ["Diagnostics are temporarily unavailable."]}
        health["diagnostics"] = {"state": "unavailable", "reason": "diagnostics_unavailable"}
    receiver = None
    managed = True
    try:
        receiver = reconnect.managed_receiver()
    except (OSError, ValueError) as exc:
        managed = False
        warnings.append(str(exc))
    repair = {"enabled": False, "saved": False, "error": None}
    try:
        repair["enabled"] = startup.enabled()
        if repair["enabled"]:
            startup.read_profile()
            repair["saved"] = True
    except (OSError, ValueError) as exc:
        repair["error"] = str(exc)
        warnings.append(str(exc))
    session_problem = session.desktop_problem()
    graphical = session_problem is None
    if session_problem is not None:
        warnings.append(session_problem)
    can_open_desktop = _desktop_available() and (
        graphical or session.desktop_problem(require_active=False) is None)
    display_available = graphical and _display_available()
    settings_available = health["settings"]["state"] == "available"
    services = {"listener": _service_state(units[session.UNIT]),
                "receiver": _service_state(units[reconnect.UNIT])}
    reasons = {
        "settings": None if settings_available else "settings_unreadable",
        "refresh_display": None if display_available else "display_unavailable" if graphical else "session_unavailable",
        "receiver": ("settings_unreadable" if not settings_available else "unmanaged_unit" if not managed
                     else "manager_unavailable" if services["receiver"]["state"] == "unknown"
                     else None if display_available else "display_unavailable" if graphical else "session_unavailable"),
    }
    return {
        "version": VERSION, "settings": values, "revision": revision,
        "diagnostics": report, "health": health,
        "services": services,
        "receiver": {"id": receiver[0] if receiver else None,
                     "trigger": receiver[1] if receiver else None,
                     "port": receiver[2] if receiver and len(receiver) == 3 else None},
        "startup": repair,
        "capabilities": {"operations": True, "refresh_display": display_available,
                         "open_desktop": can_open_desktop,
                         "receiver": reasons["receiver"] is None,
                         "settings": settings_available,
                         "listener": graphical and settings_available and services["listener"]["state"] != "unknown",
                         "startup": graphical and settings_available and repair["error"] is None},
        "capability_reasons": reasons,
        "warnings": warnings,
    }


def _command(*arguments):
    """Reuse installed CLI behavior and capture output before forming JSON."""
    result = subprocess.run([sys.executable, str(ROOT / "bin/8bitdo-linux"), *arguments],
                            stdin=subprocess.DEVNULL, capture_output=True, text=True,
                            errors="replace", timeout=110)
    if result.returncode:
        detail = (result.stderr.strip() or result.stdout.strip())[-2000:]
        raise RuntimeError(detail or "Button Buddy could not complete the action.")


def _open_desktop():
    if not _desktop_available():
        raise RequestError("desktop_unavailable", "Switch to Desktop Mode and open Button Buddy from the application menu. Check that its desktop dependencies are installed.")
    from . import browser_launch
    env = browser_launch.desktop_environment()
    command = browser_launch.transient_command(env, "gui")
    result = subprocess.run(command, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                            text=True, errors="replace", timeout=15)
    if result.returncode:
        raise RuntimeError("Could not request the desktop app. Open it from your desktop application menu.")
    return {"message": "Browser app launch requested. Exit Big Picture to see it."}


def dispatch(request):
    if not isinstance(request, dict) or set(request) != {"api_version", "action", "parameters"}:
        raise RequestError("invalid_request", "Provide api_version, action and parameters.")
    if type(request["api_version"]) is not int or request["api_version"] != API_VERSION:
        raise RequestError("unsupported_api", "Update Button Buddy and its companion to compatible versions.")
    action, parameters = request["action"], request["parameters"]
    if not isinstance(action, str) or action not in ACTIONS or not isinstance(parameters, dict):
        raise RequestError("invalid_request", "Unknown action or invalid parameters.")
    if os.geteuid() == 0 or os.getuid() != os.geteuid():
        raise RequestError("wrong_user", "Run Button Buddy as your normal desktop user, without sudo.")

    if action == "status":
        _keys(parameters, ())
        return status()
    if action == "operation_status":
        _keys(parameters, ("id",))
        record = operations.query(parameters["id"])
        return record or {"operation_id": parameters["id"], "state": "not_found"}
    if action == "settings":
        _keys(parameters, ("changes", "revision"))
        changes, revision = parameters["changes"], parameters["revision"]
        if (not isinstance(changes, dict) or not changes or set(changes) - EDITABLE_SETTINGS
                or not all(isinstance(value, str) for value in changes.values())
                or not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{64}", revision)):
            raise RequestError("invalid_request", "Choose supported settings and reload their current values.")
        config.save(changes, expected_revision=revision)
        values, revision = config.snapshot()
        return {"message": "Settings saved.", "settings": values, "revision": revision}

    # Opening the browser does not act on the desktop or controller. KRDP may
    # intentionally leave its graphical session inactive on the physical seat.
    _require_graphical(require_active=action != "open_desktop")
    if ((action in {"listener", "receiver"} and parameters.get("enabled") is True)
            or (action == "startup" and parameters.get("operation") == "enable")):
        try:
            config.load()
        except (OSError, ValueError):
            raise RequestError("settings_unreadable", "Repair your preserved settings before enabling saved actions.")
    if action == "refresh_display":
        _keys(parameters, ("confirm",))
        _confirm(parameters)
        if not _display_available():
            raise RequestError("display_unavailable", "TV refresh needs Plasma Wayland and kscreen-doctor.")
        # The existing display code restores power in finally and defers stop signals.
        display.dpms_refresh(apply=True)
        return {"message": "Requested display power on after the refresh."}
    if action == "listener":
        _keys(parameters, ("enabled",))
        enabled = _boolean(parameters, "enabled")
        _command("enable" if enabled else "disable")
        return {"message": "Resume listener enabled." if enabled else "Resume listener disabled."}
    if action == "receiver":
        _keys(parameters, ("enabled",), ("id", "trigger", "port"))
        enabled = _boolean(parameters, "enabled")
        # Reject custom units rather than rewriting a managed-looking prefix.
        reconnect.managed_receiver()
        if enabled:
            _keys(parameters, ("enabled", "id", "trigger"), ("port",))
            if (not isinstance(parameters["id"], str)
                    or parameters["trigger"] not in ("xbox", "connect")):
                raise RequestError("invalid_request", "Select a receiver and a supported trigger.")
            receiver = reconnect.device_id(parameters["id"])
            if not _display_available():
                raise RequestError("display_unavailable", "Controller TV refresh needs Plasma Wayland and kscreen-doctor.")
            port = parameters.get("port")
            if port is not None and not isinstance(port, str):
                raise RequestError("invalid_request", "Choose a specific receiver USB port.")
            port = reconnect.resolve_port(receiver, port)
            _command("reconnect", "enable", "--id", receiver, "--port", port,
                     "--trigger", parameters["trigger"], "--apply")
        else:
            _keys(parameters, ("enabled",))
            _command("reconnect", "disable", "--apply")
        return {"message": "Controller monitoring enabled." if enabled else "Controller monitoring disabled."}
    if action == "startup":
        _keys(parameters, ("operation", "confirm"))
        _confirm(parameters)
        operation = parameters["operation"]
        if operation not in ("enable", "disable", "restore"):
            raise RequestError("invalid_request", "Choose a supported saved-setup action.")
        _command("startup", operation)
        return {"message": {"enable": "Saved the current setup for login.",
                            "disable": "Login repair disabled.",
                            "restore": "Saved setup restored."}[operation]}
    _keys(parameters, ())
    return _open_desktop()


def _respond(request):
    envelope = {"api_version": API_VERSION}
    try:
        # Existing human-readable progress belongs on stderr, never in the JSON stream.
        with redirect_stdout(sys.stderr):
            result = dispatch(request)
        return {**envelope, "ok": True, "result": result}
    except RequestError as exc:
        code, message = exc.code, str(exc)
    except operations.OperationError as exc:
        code, message = exc.code, str(exc)
    except config.SettingsConflict as exc:
        code, message = "settings_conflict", str(exc)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        code, message = "action_failed", str(exc)
    return {**envelope, "ok": False, "error": {"code": code, "message": message[:2000]}}


def respond(request):
    parameters = request.get("parameters") if isinstance(request, dict) else None
    if not isinstance(parameters, dict) or "operation_id" not in parameters:
        return _respond(request)
    operation_id = parameters["operation_id"]
    if os.geteuid() == 0 or os.getuid() != os.geteuid():
        return {"api_version": API_VERSION, "ok": False,
                "error": {"code": "wrong_user", "message": "Run Button Buddy as your normal desktop user, without sudo."}}
    if not isinstance(request.get("action"), str) or request["action"] not in ACTIONS - {"status", "operation_status"}:
        return {"api_version": API_VERSION, "ok": False,
                "error": {"code": "invalid_request", "message": "Operation IDs are only supported for mutations."}}
    clean = {**request, "parameters": {key: value for key, value in parameters.items() if key != "operation_id"}}
    try:
        record = operations.execute(operation_id, clean, lambda: _respond(clean))
    except operations.OperationError as exc:
        return {"api_version": API_VERSION, "ok": False, "error": {"code": exc.code, "message": str(exc)}}
    metadata = {"id": record["operation_id"], "state": record["state"]}
    if record["state"] == "completed":
        return {**record["result"], "operation": metadata}
    error = record.get("error", {"code": "operation_running", "message": "This operation is still running. Query its status instead of repeating it."})
    return {"api_version": API_VERSION, "ok": False, "error": error, "operation": metadata}


def main(_args=None):
    try:
        raw = sys.stdin.read(MAX_REQUEST + 1)
        if len(raw.encode("utf-8")) > MAX_REQUEST:
            raise ValueError("Request too large.")
        request = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        reply = {"api_version": API_VERSION, "ok": False,
                 "error": {"code": "invalid_request", "message": "Provide one JSON request of at most 16 KiB."}}
    else:
        reply = respond(request)
    print(json.dumps(reply, ensure_ascii=True))
    return 0 if reply["ok"] else 1


def register(commands):
    commands.add_parser("api", help="serve one local JSON companion request on stdin").set_defaults(handler=main)
