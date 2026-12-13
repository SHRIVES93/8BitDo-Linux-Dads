"""Opt-in TV refresh when a selected physical USB gamepad returns."""
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

from . import ROOT, config, display, guide_button, session

INPUTS = Path("/proc/bus/input/devices")
UNIT = "button-buddy-reconnect.service"
DIRECTORY = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd/user"
MARKER = "# Button Buddy managed controller reconnect\n"


def joysticks(usb_id):
    """Track physical input instances, never Steam's virtual controller."""
    vendor, product = usb_id.split(":")
    found = {}
    for block in INPUTS.read_text().split("\n\n"):
        header = re.search(r"^I: .*Vendor=([0-9a-fA-F]{4}) Product=([0-9a-fA-F]{4})\b", block, re.M)
        path = re.search(r"^S: Sysfs=(.+)$", block, re.M)
        handlers = re.search(r"^H: Handlers=(.*)$", block, re.M)
        joystick = handlers and re.search(r"\bjs[0-9]+\b", handlers[1])
        if (header and tuple(x.lower() for x in header.groups()) == (vendor, product)
                and path and "/virtual/" not in path[1] and "/usb" in path[1]
                and joystick):
            found[path[1]] = joystick[0]
    return found


def identities(usb_id):
    return set(joysticks(usb_id))


def check_guide(usb_id, port=None):
    for path, node in joysticks(usb_id).items():
        if port is None or port in Path(path).parts:
            try:
                guide_button.Joystick(path, node).close()
            except (OSError, ValueError) as exc:
                raise ValueError(f"Xbox button unavailable. {exc} Check joystick access or use "
                                 "Refresh on reconnect in USB & receiver.") from exc
            return
    raise ValueError("Turn on the selected controller and let it connect first.")


def watch_guide(usb_id, apply=False):
    def refresh():
        if not apply:
            print("Xbox tap detected. Preview only, no display changes.", flush=True)
            return True
        try:
            session.update_environment()
            if not session.active_desktop():
                print("No active local desktop. Press Xbox again when ready.", flush=True)
                return False
            display.dpms_refresh(apply=True)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"Xbox refresh failed: {exc}", file=sys.stderr, flush=True)
            return False
        return True

    print("Connect the controller, then tap Xbox once. Stop with Ctrl+C.", flush=True)
    guide_button.watch(lambda: joysticks(usb_id), refresh)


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


def watch(usb_id, apply=False):
    # Baseline suppresses a flash on login, restart or enabling the service.
    state = Connections(identities(usb_id))
    print("Watching controller reconnections. Stop with Ctrl+C.", flush=True)
    while True:
        time.sleep(0.5)
        if not state.update(identities(usb_id), time.monotonic()):
            continue
        if not apply:
            print("Controller connected. Preview only, no display changes.", flush=True)
            continue
        try:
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


def unit_text(usb_id, trigger="xbox"):
    # The original v0.19 and v0.20 unit had no explicit trigger.
    option = {"xbox": " --trigger xbox", "connect": " --trigger connect", "legacy": ""}[trigger]
    return (MARKER + "[Unit]\nDescription=Button Buddy controller reconnect TV refresh\n\n"
            "[Service]\nType=simple\nExecStart=" + quote(ROOT / "bin/8bitdo-linux")
            + " reconnect watch --id " + usb_id + option + " --apply\nRestart=on-failure\nRestartSec=10\n"
            "TimeoutStopSec=15\n\n[Install]\nWantedBy=default.target\n")


def inspect_unit():
    """Classify the on-disk watcher without adopting edits or following links.

    Only an exact generated unit yields trusted settings. The legacy template
    has no --trigger flag and remains recognized for upgrade and rollback.
    Service-manager overrides are checked separately by setup and repair.
    """
    target = DIRECTORY / UNIT
    result = {"state": "foreign", "id": None, "trigger": None}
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
    if not content.startswith(MARKER):
        return result
    match = re.search(r" --id (2dc8:[0-9a-f]{4}) ", content)
    if match:
        for trigger in ("xbox", "connect", "legacy"):
            if content == unit_text(match[1], trigger):
                return {"state": "pristine", "id": match[1], "trigger": trigger}
    return {**result, "state": "modified"}


def managed_receiver():
    """Return saved-profile settings only for a recognized generated watcher."""
    unit = inspect_unit()
    if unit["state"] not in ("missing", "pristine"):
        raise ValueError("Custom controller watcher. Left unchanged; review its service file manually.")
    return [unit["id"], unit["trigger"]] if unit["state"] == "pristine" else None


def manager(*args):
    return subprocess.run(["systemctl", "--user", *args], check=True, timeout=30)


def control(args):
    trigger = getattr(args, "trigger", "xbox")
    target = DIRECTORY / UNIT
    if args.action == "status":
        subprocess.run(["systemctl", "--user", "--no-pager", "status", UNIT], timeout=15)
        return 0
    managed_receiver()
    if not args.apply:
        print(unit_text(args.id, trigger) if args.action == "enable" else "Stop and remove " + UNIT)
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
    if trigger == "xbox":
        check_guide(args.id)
    manager("show", "--property=Version", "--quiet")
    text = unit_text(args.id, trigger)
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
        print("Connected? Tap Xbox once to refresh. Reconnect to arm the next tap.")
    else:
        print("TV refresh enabled on reconnect. Turn the controller off and on to test.")


def device_id(value):
    value = value.lower()
    if not re.fullmatch(r"2dc8:[0-9a-f]{4}", value):
        raise ValueError("Choose an 8BitDo USB ID such as 2dc8:2031.")
    return value


def register(commands):
    parser = commands.add_parser("reconnect", help="refresh the TV with Xbox after your gamepad connects")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("watch", "enable", "disable", "status"):
        cmd = actions.add_parser(name)
        if name in ("watch", "enable"):
            cmd.add_argument("--trigger", choices=("connect", "xbox"), default="xbox",
                             help="first standalone Xbox tap (default) or automatic refresh on connect")
            cmd.add_argument("--id", required=True, type=device_id, help="physical 8BitDo USB vendor:product")
        if name != "status":
            cmd.add_argument("--apply", action="store_true", help="allow display refresh or change the login service")
        cmd.set_defaults(handler=run_watch if name == "watch" else _change)


def _change(args):
    from . import startup
    if args.action not in ("enable", "disable") or not args.apply:
        return control(args)
    with config.transaction():
        result = control(args)
        startup.remember(receiver=[args.id, args.trigger] if args.action == "enable" else None)
        return result


def run_watch(args):
    return (watch_guide if args.trigger == "xbox" else watch)(args.id, args.apply)
