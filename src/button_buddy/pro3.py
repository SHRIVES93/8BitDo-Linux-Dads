"""Opt-in, port-specific 8BitDo Pro 3 receiver layouts and Home shortcuts."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import socket
import stat
import subprocess
import tempfile
import threading
import time

from . import APP_NAME, ROOT, config, display, pro3_input, reconnect, session, steam, systemd, usb


IDS = ("2dc8:310b", "2dc8:3109")
LAYOUTS = {"switch": "Nintendo Switch Pro", "xinput": "XInput"}
ERRORS = (ValueError, OSError, RuntimeError, subprocess.SubprocessError)
TOOL = ROOT / "bin/8bitdo-linux"


def receiver(port, identity):
    """Never follow an ID change, another receiver, or a similarly named gamepad."""
    reconnect.device_port(port)
    if identity not in IDS:
        raise ValueError("Select the Pro 3 2.4 GHz receiver. Bluetooth, cables and generic Switch devices are unsupported.")
    pad = usb.selected(port)
    if (pad["id"] != identity or pad["port"] != port or
            pad["name"].casefold() != "8bitdo pro 3 receiver"):
        raise ValueError("The USB port, ID or Pro 3 receiver name changed. Look again and choose the active receiver.")
    if len(pad["gamepads"]) != 1:
        if pad["xpad_candidate"] and not pad["gamepads"]:
            raise ValueError("An Xbox interface needs xpad. Review the driver in TV & Steam, then return to Connect.")
        raise ValueError("Need one active gamepad. Undock, set S/X, press Start and wait for a solid light. "
                         "Choose Look again and select the active receiver.")
    return pad["gamepads"][0]


def path(port):
    return reconnect.DIRECTORY / ("button-buddy-pro3-" + reconnect.device_port(port) + ".service")


def unit_text(port, identity, layout, *, brand=APP_NAME):
    reconnect.device_port(port)
    if identity not in IDS or layout not in LAYOUTS:
        raise ValueError("Invalid Pro 3 layout or receiver.")
    return (f"# {brand} managed Pro 3 layout\n[Unit]\nDescription={brand} Pro 3 on " + port +
            "\nPartOf=graphical-session.target\nConditionFileIsExecutable=" + str(TOOL).replace("%", "%%") +
            "\n\n[Service]\nType=simple\nNotifyAccess=main\nExecStart=" + reconnect.quote(TOOL) +
            f" pro3 watch --port {port} --id {identity} --layout {layout}\n"
            "Restart=on-failure\nRestartSec=5\nTimeoutStopSec=20\n\n[Install]\nWantedBy=default.target\n")


def saved(port, identity):
    target = path(port)
    try:
        info = target.lstat()
    except FileNotFoundError:
        return "off"
    if stat.S_ISREG(info.st_mode) and info.st_size <= 8192:
        content = target.read_bytes()
        for layout in LAYOUTS:
            # Accept only exact generated files, including the original preview.
            for brand in (APP_NAME, "Button Buddy"):
                if content == unit_text(port, identity, layout, brand=brand).encode():
                    return layout
    raise ValueError("A different or edited Pro 3 service exists on this port. Review it before making changes.")


def inspect(port, identity):
    """Reject other installations, overrides and stale service registrations."""
    target = path(port)
    layout = saved(port, identity)
    state = systemd.unit_state(target.name, user=True,
                               properties=(*systemd.UNIT_PROPERTIES, "StatusText", "NeedDaemonReload", "MainPID"))
    if not state or not state.get("LoadState"):
        raise RuntimeError("The systemd user manager is unavailable. Sign in to your desktop and check again.")
    if (state.get("DropInPaths") or state.get("NeedDaemonReload") == "yes" or
        (layout == "off" and (state["LoadState"] != "not-found" or state.get("FragmentPath")
                              or state.get("ActiveState") not in ("inactive", "failed"))) or
        (layout != "off" and (state["LoadState"] != "loaded" or state.get("FragmentPath") != str(target)
                              or state.get("UnitFileState") not in ("enabled", "disabled")
                              or state.get("ActiveState") not in ("active", "inactive", "failed")))):
        raise ValueError("Pro 3 service registration changed or has overrides. Review the user service first.")
    return {"current": layout, "enabled": state.get("UnitFileState") == "enabled",
            "pid": int(state.get("MainPID") or 0),
            "active": state.get("ActiveState") == "active", "status": state.get("StatusText", "")}


def running(state):
    return (state["current"] in LAYOUTS and state["enabled"] and state["active"]
            and state["status"] == "Mapping " + state["current"])


def _write(target, content):
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(content.encode())
            stream.flush()
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)


def apply(port, identity, layout, previous):
    """Called inside the settings lock after a fresh, exact review."""
    target = path(port)
    old = previous["current"]
    if inspect(port, identity) != previous:
        raise config.SettingsConflict("The Pro 3 service changed. Review it again.")
    if layout == "off":
        if old == "off":
            raise ValueError("There is no saved Pro 3 layout here.")
        reconnect.manager("disable", "--now", target.name)
        if saved(port, identity) != old:
            raise RuntimeError("Service changed during removal. Left the file in place.")
        target.unlink()
        reconnect.manager("daemon-reload")
        return
    _write(target, unit_text(port, identity, layout))
    registered = False
    try:
        reconnect.manager("daemon-reload")
        if inspect(port, identity)["current"] != layout:
            raise RuntimeError("The saved Pro 3 layout could not be verified.")
        registered = True
        reconnect.manager("enable", target.name)
        reconnect.manager("restart", target.name)
        for _ in range(24):
            state = inspect(port, identity)
            if state["current"] == layout and running(state):
                return
            if state["status"].startswith("Waiting:") and state["status"] != previous["status"]:
                break
            time.sleep(0.25)
        raise RuntimeError("Could not start the Pro 3 gamepad. " + state["status"])
    except ERRORS as failure:
        try:
            # A failed first reload leaves the manager unaware of the new
            # file. Restore owned bytes even when the bus is unavailable.
            if (saved(port, identity) != layout or
                    (registered and inspect(port, identity)["current"] != layout)):
                raise RuntimeError("The service was edited during setup.")
            if old == "off":
                if registered:
                    reconnect.manager("disable", "--now", target.name)
                target.unlink()
            else:
                _write(target, unit_text(port, identity, old))
            reconnect.manager("daemon-reload")
            if registered and old != "off":
                reconnect.manager("enable" if previous["enabled"] else "disable", target.name)
                reconnect.manager("restart" if previous["active"] else "stop", target.name)
        except ERRORS as rollback:
            raise RuntimeError(f"{failure} Check the Pro 3 service. Recovery incomplete. {rollback}") from failure
        raise RuntimeError(f"{failure} Restored the previous layout setting.") from failure


def _notify(message):
    address = os.getenv("NOTIFY_SOCKET")
    if address:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.settimeout(1)
            sock.sendto(("STATUS=" + message.replace("\n", " ")[:400]).encode(),
                        "\0" + address[1:] if address.startswith("@") else address)
    print(message, flush=True)


def _action(name):
    if not session.active_desktop():
        return False
    if name == "suspend":
        subprocess.run(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)
    elif name == "refresh":
        from . import cec
        cec.manual_refresh()
        steam.big_picture(config.load())
    else:
        display.dpms_refresh(apply=True)
    return True


def _connection(node, port, identity, layout):
    """Forward game input independently of slow login and display calls."""
    stopped = threading.Event()
    actions = []
    guard = threading.Lock()

    def request(name):
        with guard:
            if not actions:
                actions.append((name, time.monotonic()))

    def can_test():
        # Keep already queued actions outside the acknowledged test window.
        with guard:
            return not actions and not stopped.is_set()

    def ready():
        _notify("Mapping " + layout)

    solo_done = False
    last = float("-inf")
    with ThreadPoolExecutor(max_workers=1) as pool:
        device = pool.submit(pro3_input.run, node, port, identity, layout, request, ready,
                             lambda: not stopped.is_set(), can_test)
        try:
            next_check = time.monotonic() + 3
            while not device.done():
                if time.monotonic() >= next_check:
                    if not TOOL.is_file() or not session.active_desktop() or saved(port, identity) != layout:
                        break
                    next_check = time.monotonic() + 3
                with guard:
                    name, stamp = actions[0] if actions else (None, 0)
                if (name and time.monotonic() - stamp < 1 and time.monotonic() - last >= 1
                        and not (name == "home" and solo_done)):
                    try:
                        if _action(name):
                            solo_done = solo_done or name in ("home", "refresh")
                    except ERRORS as exc:
                        print(f"Home shortcut unavailable. {exc}", flush=True)
                    last = time.monotonic()
                if name:
                    with guard:
                        actions.clear()
                time.sleep(0.05)
        finally:
            stopped.set()
        device.result()


def watch(args):
    if os.geteuid() == 0:
        raise ValueError("The Pro 3 helper runs only as your desktop user.")
    port, identity, layout = args.port, args.id, args.layout
    previous = ""
    while saved(port, identity) == layout and TOOL.is_file():
        try:
            session.update_environment()
            if not session.active_desktop():
                raise RuntimeError("Sign in to the active local desktop.")
            node = receiver(port, identity)
            previous = ""
            _connection(node, port, identity, layout)
            message = "Waiting: reconnect your controller."
        except ERRORS as exc:
            message = "Waiting: " + str(exc)
        if message != previous:
            _notify(message)
            previous = message
        time.sleep(2)


def register(commands):
    group = commands.add_parser("pro3", help="manage a saved Pro 3 2.4 GHz layout")
    actions = group.add_subparsers(dest="action", required=True)
    for action in ("watch", "disable"):
        parser = actions.add_parser(action)
        parser.add_argument("--port", type=reconnect.device_port, required=True)
        parser.add_argument("--id", choices=IDS, required=True)
        if action == "watch":
            parser.add_argument("--layout", required=True, choices=LAYOUTS)
            parser.set_defaults(handler=watch)
        else:
            parser.add_argument("--apply", action="store_true")
            parser.set_defaults(handler=disable)


def disable(args):
    if not args.apply:
        print("Stop and remove " + path(args.port).name + ". Pass --apply to proceed.")
        return
    if os.geteuid() == 0:
        raise ValueError("Run as your desktop user.")
    with config.transaction():
        apply(args.port, args.id, "off", inspect(args.port, args.id))
