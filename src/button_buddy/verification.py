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

from . import ROOT, VERSION, config, controller_profiles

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
    fields = {key: target.get(key) for key in ("key", "kind", "id", "port", "adapter")}
    profile = _linked(target)
    if profile:
        # Several gamepads can appear as one emulated USB identity. Never
        # copy a successful test to another model or connection method.
        fields.update(model=profile["model_id"], via=profile.get("connection_type", "auto"))
    return _digest(fields)


def _linked(target):
    binding = controller_profiles.binding_for(target)
    return controller_profiles.find_by_binding(controller_profiles.load(), binding) if binding else None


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
        shared = wake.shared_root(device)
        if usb.device_id(path) != expected:
            return unknown  # Unplugged or replaced while the policy was read.
        # Keep no product names, other devices' policy owners or error text.
        parents = [{key: parent.get(key) for key in ("kind", "port", "id", "wakeup")}
                   for parent in device["parents"]]
        receiver_known = device["wakeup"] in ("enabled", "disabled") and not policy.get("reason")
        # An absent receiver switch is expected for a direct Pro 3 using
        # shared wake. Never excuse an unreadable switch or a policy error.
        shared_known = (shared is not None and shared["managed"] and shared["state"] == "enabled"
                        and device["wakeup"] in ("unavailable", "unsupported")
                        and not policy.get("managed") and policy.get("reason") == wake.NO_SWITCH)
        complete = ((receiver_known or shared_known)
                    and policy.get("managed_identity") in (None, expected)
                    and all(parent["wakeup"] in ("enabled", "disabled", "unsupported") for parent in parents))
        result = {"complete": complete, "state": device["wakeup"], "path": _digest(parents),
                  "saved_state": policy.get("saved_state"), "managed": bool(policy.get("managed")),
                  "persistent": bool(policy.get("persistent")), "include_parents": bool(policy.get("include_parents")),
                  "identity_matches": policy.get("managed_identity") in (None, expected)}
        if shared:
            result["shared_hub"] = {"identity": _digest(shared["key"]), "state": shared["state"],
                                    "managed": shared["managed"], "persistent": shared["managed"]}
        return result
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
    from . import doctor, pro3, reconnect, session
    if not set(checks) <= set(CHECKS):
        raise ValueError("Choose supported verification checks.")
    settings = config.load()
    linked = _linked(target) or {}
    gated = any(item.get("wake_launch") for item in controller_profiles.load())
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
    layout = None
    if (target.get("id") in pro3.IDS and target.get("port")
            and set(checks) & {"input", "trigger", "picture", "audio"}):
        try:
            if pro3.saved(target["port"], target["id"]) != "off":
                state = pro3.inspect(target["port"], target["id"])
                layout = {"layout": state["current"], "active": pro3.running(state)}
        except pro3.ERRORS:
            layout = {"layout": "unknown", "active": False}
    result = {}
    for check in checks:
        facts = {**common, "settings": {key: settings[key] for key in RELEVANT[check]}, "complete": True}
        if layout and check != "wake":
            facts["pro3"] = layout
            facts["complete"] &= layout["active"]
        if check in {"trigger", "picture", "audio"}:
            facts.update(watcher=watcher, services={"watcher": services["watcher"]})
            if gated or linked.get("shortcuts"):
                facts["controller_actions"] = _digest([gated, linked.get("wake_launch", False),
                                                       linked.get("shortcuts", controller_profiles.DISABLED)])
            facts["complete"] &= services["watcher"]["complete"] and watcher_readable
        if check in {"picture", "audio"}:
            facts["services"]["listener"] = services["listener"]
            facts["complete"] &= services["listener"]["complete"]
        if check in {"wake", "picture", "audio"}:
            facts["usb_wake"] = wake
            facts["complete"] &= wake["complete"]
            if target.get("kind") == "bluetooth-controller" and type(target.get("wake_allowed")) is bool:
                facts["bluetooth_wake_allowed"] = target["wake_allowed"]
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


PUBLIC_DESKTOPS = {"Plasma", "GNOME", "Xfce", "Cinnamon", "MATE", "LXQt", "Sway", "Hyprland", "other", "unknown"}
PUBLIC_SESSIONS = {"wayland", "x11", "tty", "unknown"}
PUBLIC_STATES = {"active", "inactive", "failed", "activating", "deactivating", "missing", "unknown",
                 "active, disabled at login", "active, disabled at boot"}
PUBLIC_WAKE = {"enabled", "disabled", "unsupported", "unavailable", "unreadable"}
PUBLIC_ENABLEMENT = {"enabled", "disabled", "enabled-runtime", "masked", "masked-runtime", "static", "indirect",
                     "linked", "linked-runtime", "alias", "generated", "transient", "missing", "unknown"}


def _matches(value, pattern):
    return isinstance(value, str) and len(value) <= 128 and re.fullmatch(pattern, value) is not None


def _choice(value, choices):
    return isinstance(value, str) and value in choices


def _public_context(facts, check):
    """An export schema, deliberately independent of the local history schema."""
    result = {}
    for field, pattern in (("version", r"[0-9]+\.[0-9]+\.[0-9]+"),
                           ("kernel", r"[0-9]+(?:\.[0-9]+){1,3}"), ("source_commit", r"[0-9a-f]{40}")):
        if _matches(facts.get(field), pattern):
            result[field] = facts[field]
    for field, choices in (("desktop", PUBLIC_DESKTOPS), ("session", PUBLIC_SESSIONS)):
        if _choice(facts.get(field), choices):
            result[field] = facts[field]
    if type(facts.get("complete")) is bool:
        result["complete"] = facts["complete"]
    values = facts.get("settings")
    if isinstance(values, dict):
        # A display output identifier may be an arbitrary user-chosen label.
        # Numeric modes and fixed preference values remain useful for support.
        result["settings"] = {key: values[key] for key in RELEVANT[check] if key != "KSCREEN_OUTPUT"
                              and _matches(values.get(key), config.FIELDS[key])}
    services = facts.get("services")
    if isinstance(services, dict):
        result["services"] = {}
        for name in ("watcher", "listener"):
            item = services.get(name)
            if not isinstance(item, dict):
                continue
            public = {field: item[field] for field, choices in (
                ("load", {"loaded", "masked", "missing", "unknown"}),
                ("active", {"active", "inactive", "failed", "unknown"}), ("enabled", PUBLIC_ENABLEMENT))
                if _choice(item.get(field), choices)}
            if type(item.get("complete")) is bool:
                public["complete"] = item["complete"]
            result["services"][name] = public
    wake = facts.get("usb_wake")
    if isinstance(wake, dict):
        public = {field: wake[field] for field in ("complete", "managed", "persistent", "include_parents", "identity_matches")
                  if type(wake.get(field)) is bool}
        for field in ("state", "saved_state"):
            if _choice(wake.get(field), PUBLIC_WAKE):
                public[field] = wake[field]
        shared = wake.get("shared_hub")
        if isinstance(shared, dict) and _choice(shared.get("state"), {"enabled", "disabled"}):
            public["shared_hub"] = {"state": shared["state"], **{
                field: shared[field] for field in ("managed", "persistent") if type(shared.get(field)) is bool}}
        result["usb_wake"] = public
    return result


def _public_observation(item):
    result = {"check": item["check"], "answer": item["answer"],
              "context": _public_context(item["context"], item["check"])}
    if _matches(item["date"], r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)"):
        try:
            result["date"] = datetime.fromisoformat(item["date"].replace("Z", "+00:00")).isoformat()
        except ValueError:
            pass
    return result


def _public_diagnostics(report, target):
    from . import power_on_catalog, usb
    result = {"schema": 1, "usb": []}
    if _matches(report.get("version"), r"[0-9]+\.[0-9]+\.[0-9]+"):
        result["version"] = report["version"]
    distribution = report.get("distribution")
    names = r"(?:arch|cachyos|manjaro|debian|ubuntu|linuxmint|fedora|bazzite|steamos|chimeraos|opensuse-tumbleweed|opensuse-leap|other|unknown)"
    if _matches(distribution, names + r"(?: [0-9]{1,4}(?:\.[0-9]{1,3}){0,2})?"):
        result["distribution"] = distribution
    for field, choices in (("desktop", PUBLIC_DESKTOPS), ("session", PUBLIC_SESSIONS),
                           ("bluez", PUBLIC_STATES), ("watcher", PUBLIC_STATES), ("listener", PUBLIC_STATES)):
        if _choice(report.get(field), choices):
            result[field] = report[field]
    for field in ("kscreen", "bluetoothctl", "native_steam", "flatpak_steam", "steam_hook", "big_picture"):
        if type(report.get(field)) is bool or (field in report and report[field] is None):
            result[field] = report[field]
    selected = report.get("usb")
    if isinstance(selected, list):
        for device in selected:
            if (not isinstance(device, dict) or device.get("id") != target.get("id")
                    or device.get("port") != target.get("port") or not _matches(device.get("id"), usb.USB_ID.pattern)
                    or not _matches(device.get("port"), usb.PORT.pattern)):
                continue
            public = {"id": device["id"], "port": device["port"]}
            for field in ("gamepad", "xpad"):
                if type(device.get(field)) is bool:
                    public[field] = device[field]
            if _choice(device.get("wake"), PUBLIC_WAKE):
                public["wake"] = device["wake"]
            result["usb"].append(public)
    power = report.get("power_on")
    if isinstance(power, dict):
        public = {}
        if _choice(power.get("status"), {"unknown", "documented", "unsupported"}):
            public["status"] = power["status"]
        if _choice(power.get("profile"), {item.key for item in power_on_catalog.CATALOG}):
            public["profile"] = power["profile"]
        for field, expected in (("firmware_settings", "not_checked"), ("receiver", "unverified")):
            if power.get(field) == expected:
                public[field] = expected
        result["power_on"] = public
    return result


def support_report(target):
    """Return an explicit local export; never send it or include other devices/logs."""
    from . import doctor, usb
    observations = [_public_observation(item) for item in history(target)]
    report = _public_diagnostics(doctor.report(include_decky=False), target)
    return {"schema": 1, "created": datetime.now(timezone.utc).isoformat(),
            "selected_usb_id": target["id"] if _matches(target.get("id"), usb.USB_ID.pattern) else None, "diagnostics": report,
            "observations": observations,
            "notice": "User observations, not hardware certification. Review before sharing; nothing was uploaded."}


def write_report(target, path):
    report = support_report(target)
    with open(path, "x", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    return report
