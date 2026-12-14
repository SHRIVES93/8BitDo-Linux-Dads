"""Private dated user observations, independent of UI lifetime or process health."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import tempfile
import uuid

from . import ROOT, VERSION, config

CHECKS = ("input", "trigger", "wake", "picture", "audio")
RELEVANT = {
    "input": ("STEAM_CLIENT", "START_STEAM", "OPEN_STEAM_BIG_PICTURE"),
    "trigger": ("WAKE_DISPLAY", "REFRESH_DISPLAY_DPMS", "REFRESH_DISPLAY_MODE", "KSCREEN_OUTPUT"),
    "wake": (),
    "picture": ("RESUME_DELAY", "WAKE_DISPLAY", "REFRESH_DISPLAY_DPMS", "REFRESH_DISPLAY_MODE",
                "KSCREEN_OUTPUT", "KSCREEN_TEMP_MODE", "KSCREEN_RETURN_MODE"),
    "audio": ("RESUME_DELAY", "WAKE_DISPLAY", "REFRESH_DISPLAY_DPMS", "REFRESH_DISPLAY_MODE",
              "KSCREEN_OUTPUT", "KSCREEN_TEMP_MODE", "KSCREEN_RETURN_MODE"),
}
LIMIT = 2000
MAX_BYTES = 4 * 1024 * 1024


def _path():
    return config.CONFIG.parent / "verification.json"


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def identity(target):
    if not isinstance(target, dict) or not isinstance(target.get("key"), str) or not target["key"]:
        raise ValueError("Choose a specific controller connection before recording a result.")
    # Do not persist Bluetooth addresses, nicknames or arbitrary user labels.
    return _digest({key: target.get(key) for key in ("key", "kind", "id", "port", "adapter")})


def _usb_context(target):
    """Read only the selected port and its actual ancestors, never input nodes."""
    from . import usb, wake
    unknown = {"complete": False, "state": "unavailable"}
    port, expected = target.get("port"), target.get("id")
    if (not isinstance(port, str) or not usb.PORT.fullmatch(port)
            or not isinstance(expected, str) or not usb.USB_ID.fullmatch(expected)):
        return unknown
    try:
        path = (usb.USB / port).resolve(strict=True)
        actual = usb.device_id(path)
        if actual != expected:
            return unknown
        device = {"port": port, "id": actual, "kind": target.get("kind"),
                  "wakeup": usb.wake_state(path), "parents": list(usb._parents(path))}
        policy = wake.status(device)
        if usb.device_id(path) != expected:
            return unknown  # Unplugged or replaced while the policy was read.
        # Keep no product names, other devices' policy owners or error text.
        parents = [{key: parent.get(key) for key in ("kind", "port", "id", "wakeup")}
                   for parent in device["parents"]]
        complete = (device["wakeup"] in ("enabled", "disabled") and not policy.get("reason")
                    and policy.get("managed_identity") in (None, expected)
                    and all(parent["wakeup"] in ("enabled", "disabled", "unsupported") for parent in parents))
        return {"complete": complete, "state": device["wakeup"], "path": _digest(parents),
                "saved_state": policy.get("saved_state"), "managed": bool(policy.get("managed")),
                "persistent": bool(policy.get("persistent")), "include_parents": bool(policy.get("include_parents")),
                "identity_matches": policy.get("managed_identity") in (None, expected)}
    except (OSError, ValueError, RuntimeError):
        return unknown


def _service_context(name):
    from . import systemd
    values = systemd.unit_state(name, user=True, properties=("LoadState", "ActiveState", "UnitFileState")) or {}
    load, active, enabled = (values.get(key) for key in ("LoadState", "ActiveState", "UnitFileState"))
    if load == "not-found":
        return {"complete": True, "load": "missing", "active": "inactive", "enabled": "missing"}
    loads = ("loaded", "masked")
    states = ("active", "inactive", "failed")
    modes = ("enabled", "disabled", "enabled-runtime", "masked", "masked-runtime", "static", "indirect",
             "linked", "linked-runtime", "alias", "generated", "transient")
    return {"complete": load in loads and active in states and enabled in modes,
            "load": load if load in loads else "unknown", "active": active if active in states else "unknown",
            "enabled": enabled if enabled in modes else "unknown"}


def contexts(target, checks):
    """One bounded probe shared by the requested checks; run outside the Tk thread."""
    from . import doctor, reconnect, session
    if not set(checks) <= set(CHECKS):
        raise ValueError("Choose supported verification checks.")
    settings = config.load()
    source = None
    try:
        value = (ROOT / "BUILD_COMMIT").read_text(encoding="ascii").strip()
        if re.fullmatch(r"[0-9a-f]{40}", value):
            source = value
    except OSError:
        pass
    kernel = platform.release()
    kernel_fingerprint = _digest(kernel)
    # Kernel builds can contain arbitrary private suffixes; export the numeric version.
    kernel = re.match(r"[0-9]+(?:\.[0-9]+){1,3}", kernel)
    common = {"context_version": 2, "version": VERSION, "source_commit": source,
             "kernel": kernel[0] if kernel else "unknown", "kernel_fingerprint": kernel_fingerprint, "desktop": doctor._desktop(),
             "session": "wayland" if os.getenv("WAYLAND_DISPLAY") else "x11" if os.getenv("DISPLAY") else "unknown"}
    services = {}
    watcher = None
    watcher_readable = True
    if set(checks) & {"trigger", "picture", "audio"}:
        services["watcher"] = _service_context(reconnect.UNIT)
        path = reconnect.DIRECTORY / reconnect.UNIT
        try:
            if path.is_symlink() or (path.exists() and not path.is_file()):
                watcher_readable = False
            elif path.is_file():
                with path.open("rb") as stream:
                    contents = stream.read(65537)
                watcher_readable = len(contents) <= 65536
                watcher = hashlib.sha256(contents).hexdigest() if watcher_readable else None
        except OSError:
            watcher_readable = False
    if set(checks) & {"picture", "audio"}:
        services["listener"] = _service_context(session.UNIT)
    wake = _usb_context(target) if set(checks) & {"wake", "picture", "audio"} else None
    result = {}
    for check in checks:
        facts = {**common, "settings": {key: settings[key] for key in RELEVANT[check]}, "complete": True}
        if check in {"trigger", "picture", "audio"}:
            facts.update(watcher=watcher, services={"watcher": services["watcher"]})
            facts["complete"] &= services["watcher"]["complete"] and watcher_readable
        if check in {"picture", "audio"}:
            facts["services"]["listener"] = services["listener"]
            facts["complete"] &= services["listener"]["complete"]
        if check in {"wake", "picture", "audio"}:
            facts["usb_wake"] = wake
            facts["complete"] &= wake["complete"]
        result[check] = facts
    return result


def context(target, check):
    return contexts(target, (check,))[check]


def _read():
    try:
        with _path().open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return {"schema": 1, "observations": []}
    if len(raw) > MAX_BYTES:
        raise ValueError("Verification history is too large. Preserve the file and review it locally.")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("observations"), list):
        raise ValueError("Unsupported verification history. The file was preserved.")
    for item in data["observations"]:
        if (not isinstance(item, dict) or item.get("check") not in CHECKS
                or item.get("answer") not in ("yes", "no", "skip")
                or not all(isinstance(item.get(key), str) for key in ("device", "date", "id", "fingerprint"))
                or not isinstance(item.get("context"), dict)):
            raise ValueError("Verification history needs review. The file was preserved.")
    return data


@contextmanager
def _lock():
    _path().parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd = os.open(_path().with_suffix(".lock"), os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another window is saving a result. Try your answer again.")
        yield


def record(target, check, answer):
    return record_many(target, {check: answer})[0]


def record_many(target, answers):
    """Persist one answer or a trial's invalidations in one atomic write."""
    if not answers or any(check not in CHECKS or answer not in ("yes", "no", "skip") for check, answer in answers.items()):
        raise ValueError("Choose a supported check and Yes, No or Not tested.")
    selected = identity(target)
    captured = contexts(target, answers)
    items = [{"id": str(uuid.uuid4()), "device": selected, "check": check, "answer": answer,
              "date": datetime.now(timezone.utc).isoformat(), "context": captured[check],
              "fingerprint": _digest(captured[check])} for check, answer in answers.items()]
    with _lock():
        data = _read()
        if len(data["observations"]) + len(items) > LIMIT:
            raise ValueError("Verification history is full. Export and archive it before recording more tests.")
        data["observations"].extend(items)
        raw = json.dumps(data, indent=2) + "\n"
        if len(raw.encode()) > MAX_BYTES:
            raise ValueError("Verification history is full. The previous history was preserved.")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=_path().parent, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
                os.replace(temporary, _path())
                directory = os.open(_path().parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            finally:
                temporary.unlink(missing_ok=True)
    return items


def history(target):
    selected = identity(target)
    return [item for item in _read()["observations"] if item["device"] == selected]


def latest(target):
    result = {}
    last = {item["check"]: item for item in history(target)}
    if not last:
        return result
    try:
        current = contexts(target, last)
    except (OSError, ValueError, RuntimeError):
        current = {}
    for item in last.values():
        facts = current.get(item["check"])
        stale = not facts or not facts["complete"] or item["fingerprint"] != _digest(facts)
        result[item["check"]] = {**item, "stale": stale}
    return result


def support_report(target):
    """Return an explicit local export; never send it or include other devices/logs."""
    from . import doctor
    report = doctor.report(include_decky=False)
    report["usb"] = [item for item in report.get("usb") or []
                     if item.get("id") == target.get("id") and item.get("port") == target.get("port")]
    observations = history(target)
    # The local selection hash is unnecessary in a shareable report.
    observations = [{key: value for key, value in item.items() if key != "device"} for item in observations]
    return {"schema": 1, "created": datetime.now(timezone.utc).isoformat(),
            "selected_usb_id": target.get("id") or None, "diagnostics": report,
            "observations": observations,
            "notice": "User observations, not hardware certification. Review before sharing; nothing was uploaded."}


def write_report(target, path):
    report = support_report(target)
    with open(path, "x", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    return report
