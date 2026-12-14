"""Read USB topology and input events without opening any input devices."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


USB = Path("/sys/bus/usb/devices")
INPUT = Path("/sys/class/input")
PORT = re.compile(r"[0-9]+-[0-9]+(?:\.[0-9]+)*")
USB_ID = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}")
# Linux drivers/input/joystick/xpad.c matches these interface descriptors
# for vendor 2dc8. Some of the same product IDs also present as ordinary HID.
XPAD_INTERFACES = {"ff:5d:01", "ff:5d:81", "ff:47:d0"}


def _read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def device_id(path):
    return (_read(path / "idVendor") + ":" + _read(path / "idProduct")).lower()


def wake_state(path):
    try:
        state = (path / "power/wakeup").read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return "unavailable"
    except (OSError, UnicodeError):
        return "unreadable"
    if not state:
        return "unsupported"
    return state if state in ("enabled", "disabled") else "unreadable"


def _node(path):
    # USB descriptor strings can contain control characters.
    name = "".join(c for c in _read(path / "product") if c.isprintable())[:128]
    return {"port": path.name, "id": device_id(path), "name": name,
            "wakeup": wake_state(path)}


def _parents(path):
    for parent in path.parents:
        if PORT.fullmatch(parent.name) and _read(parent / "bDeviceClass") == "09":
            yield dict(_node(parent), kind="hub")
        elif re.fullmatch(r"usb[0-9]+", parent.name):
            yield dict(_node(parent), kind="root")
            host = parent.parent
            yield {"port": host.name, "kind": "host", "name": "USB host",
                   "id": "", "wakeup": wake_state(host)}
            break


def _events():
    for event in sorted(INPUT.glob("event[0-9]*")):
        try:
            node = (event / "device").resolve(strict=True)
        except OSError:
            continue  # Unplugged during enumeration.
        # Linux exports key capabilities in most-significant-word-first order.
        # BTN_GAMEPAD = BTN_SOUTH = 0x130 in linux/input-event-codes.h.
        words = _read(node / "capabilities/key").split()
        index, offset = divmod(0x130, sys.maxsize.bit_length() + 1)
        try:
            gamepad = len(words) > index and bool(int(words[-1 - index], 16) & (1 << offset))
        except ValueError:
            continue  # An incomplete capability read must not abort the scan.
        yield node, "/dev/input/" + event.name, gamepad


def _describe(path, events):
    record = _node(path)
    drivers = set()
    candidate = False
    bluetooth = False
    for interface in path.glob(path.name + ":*"):
        descriptor = ":".join(_read(interface / ("bInterface" + part)).lower()
                              for part in ("Class", "SubClass", "Protocol"))
        bluetooth = bluetooth or descriptor == "e0:01:01"
        driver = interface / "driver"
        if driver.is_symlink():
            drivers.add(driver.resolve().name)
        elif record["id"].startswith("2dc8:") and descriptor in XPAD_INTERFACES:
            candidate = True
    # An event belongs to its nearest physical USB device, not every hub above
    # it. Otherwise a receiver behind a hub would make the hub look like a pad.
    attached = [(name, pad) for node, name, pad in events
                if path == next((parent for parent in node.parents
                                 if PORT.fullmatch(parent.name)
                                 and (parent / "idVendor").is_file()), None)]
    record.update(drivers=sorted(drivers), xpad_candidate=candidate,
                  inputs=[name for name, _ in attached],
                  gamepads=[name for name, pad in attached if pad],
                  parents=list(_parents(path)))
    known = record["id"].startswith("2dc8:") or record["id"] == "28de:1304"
    record["kind"] = ("hub" if _read(path / "bDeviceClass") == "09" else
                      "bluetooth" if bluetooth else "controller" if record["gamepads"]
                      else "receiver" if known else "usb")
    return record


def discover(all_devices=False):
    """List gamepad inputs, known receivers and USB Bluetooth adapters.

    Other USB products are available only through an explicit all-devices view;
    a vendor string alone cannot identify every proprietary receiver.
    """
    if not USB.is_dir():
        raise RuntimeError("USB sysfs is unavailable. Run on a Linux host with /sys mounted.")
    events = list(_events())
    devices = []
    for port in sorted(USB.iterdir()):
        if not PORT.fullmatch(port.name):
            continue
        identity = device_id(port)
        if not USB_ID.fullmatch(identity):
            continue
        try:
            record = _describe(port.resolve(strict=True), events)
        except FileNotFoundError:
            continue
        if record["id"] == identity and (all_devices or record["kind"] not in ("usb", "hub")):
            devices.append(record)
    return devices


def selected(port, all_devices=False):
    for device in discover(all_devices=all_devices):
        if device["port"] == port:
            return device
    raise ValueError(f"No matching receiver or device at {port!r}. Run 8bitdo-linux devices.")


def admin(command, *args, data=None):
    """Use system utilities by absolute path, never a shell or user-installed script."""
    def system_binary(name):
        path = shutil.which(name, path="/usr/sbin:/usr/bin:/sbin:/bin")
        if not path:
            raise RuntimeError(f"Missing {name}. Run 8bitdo-linux deps --features usb --apply.")
        return path

    if os.geteuid() == 0:
        raise RuntimeError("Run 8bitdo-linux as your normal user. It invokes sudo as needed.")
    cmd = [system_binary("sudo"), "--", system_binary(command), *args]
    result = subprocess.run(cmd, input=data, stdout=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(f"{command} failed (status {result.returncode}). See the message above.")


def _list(args):
    from . import wake
    devices = discover(all_devices=args.all)
    for device in devices:
        device["wake_policy"] = wake.status(device)
    if args.json:
        print(json.dumps(devices, indent=2))
        return 0
    if not devices:
        print("No USB controllers or known receivers found. Turn on the controller and check its mode.")
        print("Use devices --all to inspect other USB devices, including unidentified receivers.")
    for device in devices:
        port = device["port"]
        print(f"{port}  {device['id']}  {device['name']}")
        kinds = {"controller": "USB controller", "receiver": "Known receiver",
                 "bluetooth": "USB Bluetooth adapter", "hub": "USB hub", "usb": "Other USB device"}
        print("  Device type:", kinds[device["kind"]])
        print("  USB drivers:", ", ".join(device["drivers"]) or "none bound")
        print("  Input events:", ", ".join(device["inputs"]) or "none")
        print("  Gamepad events:", ", ".join(device["gamepads"]) or "none identified")
        print("  Wake:", device["wakeup"])
        policy = device["wake_policy"]
        if policy["saved_state"]:
            scope = "persistent" if policy["persistent"] else "temporary"
            if policy["managed_identity"] != device["id"]:
                scope += "; for " + policy["managed_identity"]
            saved = f"{policy['saved_state']} ({scope})"
        else:
            saved = "recovery needed" if policy["managed"] else "none"
        print("  Saved wake:", saved)
        if policy["reason"]:
            print("  Wake settings:", policy["reason"])
        for parent in device["parents"]:
            print(f"    {parent['kind']} {parent['port']} {parent['id']}  {parent['wakeup']}")
        if device["xpad_candidate"]:
            print(f"  Unbound Xbox interface. Preview: 8bitdo-linux driver {port}")
    return 0


def _driver(args):
    device = selected(args.port)
    if not device["xpad_candidate"]:
        if "xpad" in device["drivers"]:
            print(f"xpad is already bound on {args.port}.")
            return 0
        raise ValueError("No unbound 8BitDo Xbox interface here. Check the controller mode.")
    print(f"{args.port} {device['id']} has an unbound Xbox interface.")
    print("Loading xpad is system-wide and may also bind other supported controllers.")
    if not args.apply:
        print("Preview only. Add --apply to load the kernel's xpad module through sudo.")
        return 0
    admin("modprobe", "xpad")
    updated = selected(args.port)
    if updated["id"] != device["id"] or "xpad" not in updated["drivers"]:
        raise RuntimeError("Module requested, but binding was not confirmed. Recheck devices.")
    print(f"xpad bound on {args.port}. Run 8bitdo-linux devices to inspect input events.")
    return 0


def register(subparsers):
    devices = subparsers.add_parser("devices", help="List USB controllers, inputs and wake paths")
    devices.add_argument("--json", action="store_true", help="Print machine-readable USB data")
    devices.add_argument("--all", action="store_true", help="Also show other USB devices, including unidentified receivers")
    devices.set_defaults(handler=_list)
    driver = subparsers.add_parser("driver", help="Preview loading xpad for an unbound Xbox interface")
    driver.add_argument("port", metavar="PORT", help="USB port from devices, such as 1-11.4")
    driver.add_argument("--apply", action="store_true", help="Ask sudo to load the xpad kernel module")
    driver.set_defaults(handler=_driver)
