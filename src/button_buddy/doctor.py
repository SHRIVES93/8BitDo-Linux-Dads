"""Collect a limited local compatibility report without performing setup actions."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from . import APP_NAME, VERSION, config, decky, dependencies, power_on, reconnect, session, systemd, usb

OS_RELEASE = Path("/etc/os-release")


def _distribution():
    # Never echo arbitrary PRETTY_NAME, custom image names or environment values.
    try:
        lines = OS_RELEASE.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "unknown"
    fields = {}
    for line in lines:
        key, _, value = line.partition("=")
        fields[key] = value.strip("'\"")
    name = fields.get("ID")
    if name not in {"arch", "cachyos", "manjaro", "debian", "ubuntu", "linuxmint", "fedora",
                    "bazzite", "steamos", "chimeraos", "opensuse-tumbleweed", "opensuse-leap"}:
        return "other"
    version = fields.get("VERSION_ID", "")
    return name + " " + version if re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,3}){0,2}", version) else name


def _desktop():
    if "display" in dependencies.features():
        return "Plasma"
    names = os.getenv("XDG_CURRENT_DESKTOP", "").lower().split(":")
    return next((name for name in ("GNOME", "Xfce", "Cinnamon", "MATE", "LXQt", "Sway", "Hyprland")
                 if name.lower() in names), "other")


def _query(*args):
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, errors="replace", timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else ""


def _unit(name, user=False, *, fields=None):
    if fields is None:
        fields = systemd.unit_state(name, user=user,
                                    properties=("LoadState", "ActiveState", "UnitFileState")) or {}
    if fields.get("LoadState") == "not-found":
        return "missing"
    state = fields.get("ActiveState")
    if state == "active" and fields.get("UnitFileState") == "disabled":
        return "active, disabled at login" if user else "active, disabled at boot"
    return state if state in ("active", "inactive", "failed", "activating", "deactivating") else "unknown"


def _devices():
    try:
        devices = usb.discover()
    except (OSError, RuntimeError, ValueError):
        return None
    return [{"id": d["id"], "port": d["port"], "gamepad": bool(d["gamepads"]), "xpad": "xpad" in d["drivers"],
             "wake": d["wakeup"]} for d in devices]


def report(*, include_decky=True, user_units=None):
    """Use bounded public values and reuse any user-unit facts already collected."""
    user_units = user_units or {}
    desktop = _desktop()
    kind = os.getenv("XDG_SESSION_TYPE", "").lower()
    if kind not in ("x11", "wayland", "tty"):
        kind = "wayland" if os.getenv("WAYLAND_DISPLAY") else "x11" if os.getenv("DISPLAY") else "unknown"
    data = {"schema": 1, "version": VERSION, "distribution": _distribution(),
            "desktop": desktop, "session": kind, "usb": _devices(), "power_on": power_on.report()}
    tips = []
    if data["usb"] is None:
        tips.append("USB information is unavailable. Run on the Linux desktop with sysfs mounted.")
    elif not data["usb"]:
        tips.append("No matching USB device. Check the cable or receiver if using USB.")
    elif not any(device["gamepad"] for device in data["usb"]):
        tips.append("USB detected without gamepad input. Power on the controller and check its connection mode.")

    data["kscreen"] = bool(shutil.which("kscreen-doctor"))
    if desktop != "Plasma" or kind != "wayland" or not os.getenv("WAYLAND_DISPLAY"):
        tips.append("TV refresh needs a Plasma Wayland session. USB and Bluetooth tools work independently.")
    elif not data["kscreen"]:
        tips.append("For TV refresh, run button-buddy deps --features display --apply.")
    elif os.getenv("KDE_SESSION_VERSION") != "6" or not shutil.which("busctl"):
        tips.append("For Xbox/Guide/Home + X, check that Plasma 6 and busctl are available.")

    data["bluez"] = _unit("bluetooth.service")
    data["bluetoothctl"] = bool(shutil.which("bluetoothctl"))
    if not data["bluetoothctl"] or data["bluez"] == "missing":
        tips.append("For Bluetooth, run button-buddy deps --features bluetooth --apply.")
    elif not data["bluez"].startswith("active"):
        tips.append("For Bluetooth, check the BlueZ service and enable Bluetooth in desktop settings.")

    data["watcher"] = _unit(reconnect.UNIT, user=True, fields=user_units.get(reconnect.UNIT))
    if data["watcher"] != "active" and any(pad["gamepad"] and pad["id"].startswith("2dc8:")
                                          for pad in data["usb"] or ()):
        tips.append("Controller TV refresh is inactive. Review setup on Home if you want it enabled.")
    data["listener"] = _unit(session.UNIT, user=True, fields=user_units.get(session.UNIT))
    if data["listener"] == "unknown":
        tips.append("Check the systemd user manager from your signed-in desktop session.")
    elif data["listener"] != "active":
        tips.append("For automatic resume actions, check for an existing Steam hook before running button-buddy enable.")

    data["native_steam"] = bool(shutil.which("steam"))
    reference = _query("flatpak", "info", "--show-ref", session.FLATPAK_ID) if shutil.which("flatpak") else ""
    data["flatpak_steam"] = None if reference is None else bool(reference)
    data["steam_hook"] = session.STEAM_HOOK.is_file() and os.access(session.STEAM_HOOK, os.X_OK)
    try:
        settings = config.load()
    except (ValueError, OSError):
        settings = {}
        tips.append("Settings could not be read. Run button-buddy config locally to investigate.")
    data["big_picture"] = None if not settings else settings["OPEN_STEAM_BIG_PICTURE"] == "1"
    if data["big_picture"]:
        if data["steam_hook"]:
            tips.append("If the existing hook opens Big Picture, run button-buddy config OPEN_STEAM_BIG_PICTURE=0 "
                        "to avoid duplicate requests.")
        if not data["native_steam"] and data["flatpak_steam"] is False:
            tips.append("No Steam launcher detected. To request Steam, run button-buddy deps --check --with-steam.")
        elif data["flatpak_steam"] is None and settings["STEAM_CLIENT"] != "native":
            tips.append("The Flatpak check failed. Check your Steam installation locally.")
        elif settings["STEAM_CLIENT"] != "auto" and not data[settings["STEAM_CLIENT"] + "_steam"]:
            tips.append("The selected Steam client is unavailable. Review STEAM_CLIENT in button-buddy config.")
    data["guidance"] = tips
    if include_decky:
        data["decky"] = decky.report()
    return data


def repairs(data):
    """Order optional destinations from prerequisites to individual preferences."""
    if data["desktop"] == "Plasma" and data["session"] == "wayland" and not data["kscreen"]:
        yield ("Install display tools", "display")
    pads = [pad for pad in data["usb"] or () if pad["id"].startswith("2dc8:")]
    if not any(pad["gamepad"] for pad in pads):
        yield ("Inspect receiver", "USB & receiver")
        if not data["bluetoothctl"]:
            yield ("Check Bluetooth tools", "bluetooth")
        else:
            yield ("Pair over Bluetooth", "Bluetooth")
    elif data["watcher"] != "active" and data["desktop"] == "Plasma" and data["session"] == "wayland":
        yield ("Review automatic setup", "Home")
    if data["big_picture"] and data["steam_hook"]:
        yield ("Review duplicate Steam requests", "After resume")
    elif data["big_picture"] and data["listener"] != "active":
        yield ("Inspect resume service", "After resume")
    if any(pad["wake"] != "enabled" for pad in pads) and any(pad["gamepad"] for pad in pads):
        yield ("Check wake path", "USB & receiver")


def _handle(args):
    data = report()
    if args.json:
        print(json.dumps(data, indent=2))
        return 0

    def flag(item):
        return "unknown" if item is None else "yes" if item else "no"

    print(f"{APP_NAME} {VERSION} · {data['distribution']} · {data['desktop']} · {data['session']}")
    print(f"KScreen tool {flag(data['kscreen'])} · BlueZ {data['bluez']} · bluetoothctl {flag(data['bluetoothctl'])}")
    print(f"Steam native {flag(data['native_steam'])} · Flatpak {flag(data['flatpak_steam'])}")
    print(f"Controller TV refresh {data['watcher']}")
    print(f"Listener {data['listener']} · Big Picture action {flag(data['big_picture'])} · "
          f"Steam sleep hook {flag(data['steam_hook'])}")
    for item in data["usb"] or ():
        print(f"USB {item['id']} · gamepad input {flag(item['gamepad'])} · xpad {flag(item['xpad'])} · "
              f"wake policy {item['wake']}")
    for item in data["guidance"]:
        print("-", item)
    print("\n" + power_on.describe(data["power_on"]))
    print("\n" + decky.describe(data["decky"]))
    return 0


def register(commands):
    parser = commands.add_parser("doctor", help="check local desktop and controller compatibility")
    parser.add_argument("--json", action="store_true", help="print a structured diagnostic report")
    parser.set_defaults(handler=_handle)
