"""Opt-in TV refresh when a selected physical USB gamepad returns."""
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

from . import ROOT, display, guide_button, session, usb

INPUTS = Path("/proc/bus/input/devices")
UNIT = "button-buddy-reconnect.service"
DIRECTORY = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd/user"
MARKER = "# PudgyPad managed controller reconnect\n"


class AmbiguousReceiver(ValueError):
    """An old ID-only watcher cannot safely choose a physical receiver."""


def _physical_port(path):
    return next((part for part in reversed(Path(path).parts) if usb.PORT.fullmatch(part)), None)


def _attached_ports(usb_id):
    """Read only the lightweight USB identity attributes in the watcher loop."""
    return {path.name for path in usb.USB.iterdir()
            if usb.PORT.fullmatch(path.name) and usb.device_id(path) == usb_id}


def joysticks(usb_id, port=None):
    """Track one physical USB connection, never Steam's virtual controller.

    Older generated units have no port. Keep their single-receiver behavior,
    but pause instead of watching every receiver when the USB ID is ambiguous.
    """
    vendor, product = usb_id.split(":")
    found = {}
    for block in INPUTS.read_text().split("\n\n"):
        header = re.search(r"^I: .*Vendor=([0-9a-fA-F]{4}) Product=([0-9a-fA-F]{4})\b", block, re.M)
        path = re.search(r"^S: Sysfs=(.+)$", block, re.M)
        handlers = re.search(r"^H: Handlers=(.*)$", block, re.M)
        joystick = handlers and re.search(r"\bjs[0-9]+\b", handlers[1])
        physical = _physical_port(path[1]) if path else None
        if (header and tuple(x.lower() for x in header.groups()) == (vendor, product)
                and path and "/virtual/" not in path[1] and "/usb" in path[1]
                and physical and (port is None or port == physical) and joystick):
            found[path[1]] = joystick[0]
    if port is None and len(_attached_ports(usb_id) | {_physical_port(path) for path in found}) > 1:
        raise AmbiguousReceiver("Several receivers have this USB ID. Controller refresh is paused; "
                                "select one USB port in Customize → USB & receiver and apply its trigger.")
    return found


def identities(usb_id, port=None):
    return set(joysticks(usb_id, port))


def check_guide(usb_id, port=None):
    for path, node in joysticks(usb_id, port).items():
        try:
            guide_button.Joystick(path, node).close()
        except (OSError, ValueError) as exc:
            raise ValueError(f"Xbox/Guide/Home button unavailable. {exc} Check joystick access or choose "
                             "'Controller reconnects' in Customize → USB & receiver.") from exc
        return
    raise ValueError("Turn on the selected controller and let it connect first.")


def watch_guide(usb_id, apply=False, port=None):
    ambiguous = False

    def discover():
        nonlocal ambiguous
        try:
            found = joysticks(usb_id, port)
        except AmbiguousReceiver as exc:
            if not ambiguous:
                print(str(exc), file=sys.stderr, flush=True)
            ambiguous = True
            return {}
        ambiguous = False
        return found

    def refresh():
        if not apply:
            print("Xbox/Guide/Home tap detected. Preview only, no display changes.", flush=True)
            return True
        try:
            session.update_environment()
            if not session.active_desktop():
                print("No active local desktop. Press Xbox/Guide/Home again when ready.", flush=True)
                return False
            display.dpms_refresh(apply=True)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"Xbox/Guide/Home refresh failed: {exc}", file=sys.stderr, flush=True)
            return False
        return True

    print("Connect the controller, then tap Xbox/Guide/Home once. Stop with Ctrl+C.", flush=True)
    guide_button.watch(discover, refresh)


class Connections:
    def __init__(self, initial):
        self.previous = set(initial)
        self.pending = {}
        self.last = float("-inf")

    def update(self, current, now):
        current = set(current)
        for key in current - self.previous:
            self.pending[key] = now
        self.pending = {key: since for key, since in self.pending.items() if key in current}
        self.previous = current
        if any(now - since >= 1 for since in self.pending.values()):
            self.pending.clear()
            if now - self.last >= 10:
                self.last = now
                return True
        return False


def watch(usb_id, apply=False, port=None):
    # Baseline suppresses a flash on login, restart or enabling the service.
    state = None
    ambiguous = False

    def current():
        nonlocal ambiguous
        try:
            found = identities(usb_id, port)
        except AmbiguousReceiver as exc:
            if not ambiguous:
                print(str(exc), file=sys.stderr, flush=True)
            ambiguous = True
            return None
        ambiguous = False
        return found

    initial = current()
    if initial is not None:
        state = Connections(initial)
    print("Watching controller reconnections. Stop with Ctrl+C.", flush=True)
    while True:
        time.sleep(0.5)
        found = current()
        if found is None:
            state = None
            continue
        if state is None:
            # Resolving ambiguity is not a controller reconnect event.
            state = Connections(found)
            continue
        if not state.update(found, time.monotonic()):
            continue
        if not apply:
            print("Controller connected. Preview only, no display changes.", flush=True)
            continue
        try:
            from .controller_wake import owns_reconnect
            if any(owns_reconnect(usb_id, _physical_port(path)) for path in found):
                print("This receiver uses controller wake launch. Skipped reconnect refresh.", flush=True)
                continue
            session.update_environment()
            if not session.active_desktop():
                print("Controller connected outside an active desktop. Skipped.", flush=True)
                continue
            display.dpms_refresh(apply=True)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"Reconnect refresh failed: {exc}", file=sys.stderr, flush=True)


def quote(value):
    value = str(value)
    if any(c in value for c in "\n\r\0"):
        raise ValueError("Invalid executable path.")
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'


def unit_text(usb_id, trigger="xbox", port=None):
    usb_id = device_id(usb_id)
    selected = " --port " + device_port(port) if port is not None else ""
    # The original v0.19 and v0.20 unit had no explicit trigger.
    option = {"xbox": " --trigger xbox", "connect": " --trigger connect", "legacy": ""}[trigger]
    return (MARKER + "[Unit]\nDescription=PudgyPad controller reconnect TV refresh\n\n"
            "[Service]\nType=simple\nExecStart=" + quote(ROOT / "bin/8bitdo-linux")
            + " reconnect watch --id " + usb_id + selected + option + " --apply\nRestart=on-failure\nRestartSec=10\n"
            "TimeoutStopSec=15\n\n[Install]\nWantedBy=default.target\n")


def inspect_unit():
    """Classify the on-disk watcher without adopting edits or following links.

    Only an exact generated unit yields trusted settings. The legacy template
    has no --trigger flag and remains recognized for upgrade and rollback.
    Service-manager overrides are checked separately by setup and repair.
    """
    target = DIRECTORY / UNIT
    result = {"state": "foreign", "id": None, "trigger": None, "port": None}
    try:
        mode = target.lstat().st_mode
    except FileNotFoundError:
        return {**result, "state": "missing"}
    if not stat.S_ISREG(mode):
        return result
    try:
        content = target.read_text(encoding="utf-8")
    except UnicodeError:
        return result
    legacy_header = "# Button Buddy managed controller reconnect\n[Unit]\nDescription=Button Buddy "
    if content.startswith(legacy_header):
        content = MARKER + "[Unit]\nDescription=PudgyPad " + content[len(legacy_header):]
    if not content.startswith(MARKER):
        return result
    match = re.search(r" --id (2dc8:[0-9a-f]{4})(?: --port ([0-9]+-[0-9]+(?:\.[0-9]+)*))? ", content)
    if match:
        for trigger in ("xbox", "connect", "legacy"):
            if content == unit_text(match[1], trigger, match[2]):
                return {"state": "pristine", "id": match[1], "trigger": trigger, "port": match[2]}
    return {**result, "state": "modified"}


def managed_receiver():
    """Return saved-profile settings only for a recognized generated watcher."""
    unit = inspect_unit()
    if unit["state"] not in ("missing", "pristine"):
        raise ValueError("Custom controller watcher. Left unchanged; review its service file manually.")
    if unit["state"] != "pristine":
        return None
    return [unit["id"], unit["trigger"]] + ([unit["port"]] if unit["port"] else [])


def resolve_port(usb_id, port=None):
    """Pin a new watcher, or retain the exact target of a disconnected setup."""
    usb_id = device_id(usb_id)
    saved = managed_receiver()
    if port is None and saved and len(saved) == 3 and saved[0] == usb_id:
        port = saved[2]
    if port is not None:
        port = device_port(port)
    devices = usb.discover(all_devices=True)
    if port is None:
        matches = [d["port"] for d in devices if d["id"] == usb_id]
        if len(matches) != 1:
            raise ValueError("Choose the receiver's USB port with --port or in Customize → USB & receiver. "
                             "Exactly one matching connected receiver is required when --port is omitted.")
        port = matches[0]
    selected = next((d for d in devices if d["port"] == port), None)
    if selected is not None and selected["id"] != usb_id:
        raise ValueError("A different device is now on the selected USB port. Choose the receiver again.")
    if selected is None and (not saved or saved[0] != usb_id or saved[2:] != [port]):
        raise ValueError("The selected receiver is disconnected. Reconnect it to this USB port before enabling refresh.")
    return port


def manager(*args):
    return subprocess.run(["systemctl", "--user", *args], check=True, timeout=30)


def control(args):
    trigger = getattr(args, "trigger", "xbox")
    port = getattr(args, "port", None)
    target = DIRECTORY / UNIT
    if args.action == "status":
        subprocess.run(["systemctl", "--user", "--no-pager", "status", UNIT], timeout=15)
        return 0
    saved = managed_receiver()
    if not args.apply:
        print(unit_text(args.id, trigger, port) if args.action == "enable" else "Stop and remove " + UNIT)
        if args.action == "enable" and port is None:
            print("Applying will retain the saved USB port or select the only matching receiver. "
                  "Use --port to choose one explicitly.")
        print("Preview only. Pass --apply to change this login service.")
        return 0
    if args.action == "disable":
        if target.exists():
            manager("disable", "--now", UNIT)
            target.unlink()
            manager("daemon-reload")
        return 0
    if not os.environ.get("WAYLAND_DISPLAY") or not shutil.which("kscreen-doctor"):
        raise ValueError("Enable from your Plasma Wayland terminal with kscreen-doctor installed.")
    port = resolve_port(args.id, port)
    if trigger == "xbox" and saved != [args.id, trigger, port]:
        check_guide(args.id, port)
    manager("show", "--property=Version", "--quiet")
    text = unit_text(args.id, trigger, port)
    old = target.read_text() if target.exists() else None
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    try:
        manager("daemon-reload")
        manager("enable", UNIT)
        manager("restart", UNIT)
    except (OSError, subprocess.SubprocessError):
        if old is None:
            subprocess.run(["systemctl", "--user", "disable", "--now", UNIT], timeout=30)
            target.unlink(missing_ok=True)
        else:
            target.write_text(old)
        manager("daemon-reload")
        if old is not None:
            manager("restart", UNIT)
        raise
    if trigger == "xbox":
        print("Connected? Tap Xbox/Guide/Home once to refresh. Reconnect to arm the next tap.")
    else:
        print("TV refresh enabled on reconnect. Turn the controller off and on to test.")


def device_id(value):
    value = value.lower()
    if not re.fullmatch(r"2dc8:[0-9a-f]{4}", value):
        raise ValueError("Choose an 8BitDo USB ID such as 2dc8:2031.")
    return value


def device_port(value):
    if not isinstance(value, str) or not usb.PORT.fullmatch(value):
        raise ValueError("Choose a physical USB port such as 1-11.2.")
    return value


def register(commands):
    parser = commands.add_parser("reconnect", help="refresh the TV with the Xbox/Guide/Home button after your gamepad connects")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("watch", "enable", "disable", "status"):
        cmd = actions.add_parser(name)
        if name in ("watch", "enable"):
            cmd.add_argument("--trigger", choices=("connect", "xbox"), default="xbox",
                             help="first standalone Xbox/Guide/Home tap (default) or automatic refresh on connect")
            cmd.add_argument("--id", required=True, type=device_id, help="physical 8BitDo USB vendor:product")
            cmd.add_argument("--port", type=device_port, help="physical USB connection, such as 1-11.2")
        if name != "status":
            cmd.add_argument("--apply", action="store_true", help="allow display refresh or change the login service")
        cmd.set_defaults(handler=run_watch if name == "watch" else _change)


def _change(args):
    from . import config, startup
    if args.action not in ("enable", "disable") or not args.apply:
        return control(args)
    with config.transaction():
        receiver = None
        if args.action == "enable":
            args.port = resolve_port(args.id, getattr(args, "port", None))
            receiver = [args.id, args.trigger, args.port]
        with startup.track_change(receiver=receiver):
            return control(args)


def run_watch(args):
    return (watch_guide if args.trigger == "xbox" else watch)(args.id, args.apply, args.port)
