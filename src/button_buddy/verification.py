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


def context(target, check):
    from . import doctor, reconnect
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
    facts = {"version": VERSION, "source_commit": source,
             "kernel": kernel[0] if kernel else "unknown", "kernel_fingerprint": kernel_fingerprint, "desktop": doctor._desktop(),
             "session": "wayland" if os.getenv("WAYLAND_DISPLAY") else "x11" if os.getenv("DISPLAY") else "unknown",
             "settings": {key: settings[key] for key in RELEVANT[check]}}
    if check in {"trigger", "picture", "audio"}:
        path = reconnect.DIRECTORY / reconnect.UNIT
        facts["watcher"] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    if check in {"wake", "picture", "audio"}:
        facts["wake_path"] = _digest(target.get("hubs"))
    return facts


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
    if check not in CHECKS or answer not in ("yes", "no", "skip"):
        raise ValueError("Choose a supported check and Yes, No or Not tested.")
    facts = context(target, check)
    item = {"id": str(uuid.uuid4()), "device": identity(target), "check": check, "answer": answer,
            "date": datetime.now(timezone.utc).isoformat(), "context": facts, "fingerprint": _digest(facts)}
    with _lock():
        data = _read()
        if len(data["observations"]) >= LIMIT:
            raise ValueError("Verification history is full. Export and archive it before recording more tests.")
        data["observations"].append(item)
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
    return item


def history(target):
    selected = identity(target)
    return [item for item in _read()["observations"] if item["device"] == selected]


def latest(target):
    result = {}
    last = {item["check"]: item for item in history(target)}
    for item in last.values():
        try:
            stale = item["fingerprint"] != _digest(context(target, item["check"]))
        except (OSError, ValueError):
            stale = True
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
