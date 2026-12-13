"""Opt-in TV refresh when a selected physical USB gamepad returns."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from . import ROOT, display, session

INPUTS = Path("/proc/bus/input/devices")
UNIT = "button-buddy-reconnect.service"
DIRECTORY = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd/user"
MARKER = "# Button Buddy managed controller reconnect\n"


def identities(usb_id):
    """Track physical input instances, never Steam's virtual controller."""
    vendor, product = usb_id.split(":")
    found = set()
    for block in INPUTS.read_text().split("\n\n"):
        header = re.search(r"^I: .*Vendor=([0-9a-fA-F]{4}) Product=([0-9a-fA-F]{4})\b", block, re.M)
        path = re.search(r"^S: Sysfs=(.+)$", block, re.M)
        handlers = re.search(r"^H: Handlers=(.*)$", block, re.M)
        if (header and tuple(x.lower() for x in header.groups()) == (vendor, product)
                and path and "/virtual/" not in path[1] and "/usb" in path[1]
                and handlers and re.search(r"\bjs[0-9]+\b", handlers[1])):
            found.add(path[1])
    return found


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


def unit_text(usb_id):
    return (MARKER + "[Unit]\nDescription=Button Buddy controller reconnect TV refresh\n\n"
            "[Service]\nType=simple\nExecStart=" + quote(ROOT / "bin/8bitdo-linux")
            + " reconnect watch --id " + usb_id + " --apply\nRestart=on-failure\nRestartSec=10\n"
            "TimeoutStopSec=15\n\n[Install]\nWantedBy=default.target\n")


def manager(*args):
    return subprocess.run(["systemctl", "--user", *args], check=True, timeout=30)


def control(args):
    target = DIRECTORY / UNIT
    if args.action == "status":
        subprocess.run(["systemctl", "--user", "--no-pager", "status", UNIT], timeout=15)
        return 0
    if target.is_symlink() or (target.exists() and not target.read_text().startswith(MARKER)):
        raise ValueError("A different service uses this filename. No changes made.")
    if not args.apply:
        print(unit_text(args.id) if args.action == "enable" else "Stop and remove " + UNIT)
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
    manager("show", "--property=Version", "--quiet")
    text = unit_text(args.id)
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
    print("TV refresh enabled on reconnect. Turn the controller off and on to test.")


def device_id(value):
    value = value.lower()
    if not re.fullmatch(r"2dc8:[0-9a-f]{4}", value):
        raise ValueError("Choose an 8BitDo USB ID such as 2dc8:2031.")
    return value


def register(commands):
    parser = commands.add_parser("reconnect", help="refresh the TV when an 8BitDo gamepad reconnects")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("watch", "enable", "disable", "status"):
        cmd = actions.add_parser(name)
        if name in ("watch", "enable"):
            cmd.add_argument("--id", required=True, type=device_id, help="physical 8BitDo USB vendor:product")
        if name != "status":
            cmd.add_argument("--apply", action="store_true", help="allow display refresh or change the login service")
        cmd.set_defaults(handler=(lambda a: watch(a.id, a.apply)) if name == "watch" else control)
