"""Discover Bluetooth devices and connect only the address chosen by the user."""

import json
import os
from pathlib import Path
import re
import subprocess
import time
from contextlib import contextmanager

from . import usb


ADDRESS = r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}"
ADAPTER = "org.bluez.Adapter1"
DEVICE = "org.bluez.Device1"
BUS = ("busctl", "--system", "--no-pager")
ADAPTERS = Path("/sys/class/bluetooth")


def _run(*args, timeout=8):
    try:
        result = subprocess.run(
            args, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
            text=True, errors="replace", env={**os.environ, "LC_ALL": "C"},
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Missing {args[0]}. Run 8bitdo-linux deps --features bluetooth --apply.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{args[0]} timed out. Check bluetooth.service and the controller.") from exc
    if result.returncode:
        detail = result.stderr.strip() or f"{args[0]} exited with status {result.returncode}"
        raise RuntimeError(detail)
    return result.stdout


def _paths():
    for attempt in range(2):
        try:
            return _run(*BUS, "--list", "tree", "org.bluez").splitlines()
        except RuntimeError as exc:
            if attempt:
                raise RuntimeError(f"Cannot query BlueZ. Check bluetooth.service. {exc}") from exc
            # A peripheral may vanish during recursive introspection.
            time.sleep(0.2)


def _properties(path, interface, *keys):
    # Read just the requested fields, excluding arbitrary advertisement data.
    result = _run(*BUS, "--json=short", "get-property", "org.bluez", path, interface, *keys)
    try:
        values = [json.loads(line)["data"] for line in result.split("\n") if line.strip()]
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError("Cannot read BlueZ properties. Check busctl JSON support.") from exc
    if len(values) != len(keys):
        raise RuntimeError("Incomplete response from BlueZ.")
    return dict(zip(keys, values))


def _adapter():
    adapters = [p for p in _paths() if re.fullmatch(r"/org/bluez/hci[0-9]+", p)]
    if not adapters:
        raise RuntimeError("No Bluetooth adapter found. Check the radio and bluetooth.service.")
    if len(adapters) == 1:
        return adapters[0]
    # Discovery via bluetoothctl always uses its own default adapter.
    default = re.search(rf"^Controller ({ADDRESS})\b", _run("bluetoothctl", "show"), re.M)
    if default:
        for path in adapters:
            if _properties(path, ADAPTER, "Address")["Address"].upper() == default[1].upper():
                return path
    raise RuntimeError("Could not identify the default adapter. Check bluetoothctl show.")


def _device(path):
    props = _properties(path, DEVICE, "Address", "Alias", "Paired", "Connected", "Trusted")
    # Nearby devices choose their own names. Keep terminal control codes out.
    name = "".join(c for c in props["Alias"] if c.isprintable()).strip()
    return {
        "address": props["Address"].upper(),
        "name": name or "(unnamed)",
        "paired": props["Paired"],
        "connected": props["Connected"],
        "trusted": props["Trusted"],
    }


def _devices(adapter):
    for path in _paths():
        if re.fullmatch(rf"{adapter}/dev_(?:[0-9A-Fa-f]{{2}}_){{5}}[0-9A-Fa-f]{{2}}", path):
            try:
                yield path, _device(path)
            except RuntimeError:
                # An unpaired peripheral can disappear between enumeration and Get.
                if path in _paths():
                    raise


def _controller_category(key, value):
    # Icon, Class and Appearance are optional BlueZ Device1 properties. GAP
    # appearance 0x03c3/0x03c4 and peripheral minor class 1/2 identify
    # joysticks/gamepads; keyboards, mice and generic HID do not suffice.
    return (key == "Icon" and value == "input-gaming"
            or key == "Class" and isinstance(value, int)
            and value & 0x1f00 == 0x0500 and value & 0x3c in (4, 8)
            or key == "Appearance" and value in (0x03c3, 0x03c4))


def _is_controller(path):
    """Use advertised device categories, never names, to identify game inputs."""
    for key in ("Icon", "Class", "Appearance"):
        try:
            value = _properties(path, DEVICE, key)[key]
        except RuntimeError:
            continue
        if _controller_category(key, value):
            return True
    return False


def _firmware_path(objects, device, address):
    """Find exactly one readable Firmware Revision in this pad's Device Information."""
    def values(path, interface):
        return {k: v["data"] for k, v in objects[path][interface].items()}

    pad = values(device, DEVICE)
    if (pad["Address"] != address or pad["Adapter"] != device.rsplit("/", 1)[0]
            or not all(pad[k] is True for k in ("Paired", "Trusted", "Connected", "ServicesResolved"))
            or not any(_controller_category(k, pad.get(k)) for k in ("Icon", "Class", "Appearance"))):
        return None

    # Ignore the cached Value, PnP ID, and hardware and software revisions.
    services = [path for path in objects if re.fullmatch(device + r"/service[0-9a-fA-F]+", path)
                and values(path, "org.bluez.GattService1")["UUID"] == "0000180a-0000-1000-8000-00805f9b34fb"]
    if len(services) != 1 or values(services[0], "org.bluez.GattService1")["Device"] != device:
        return None
    service = services[0]
    matches = []
    for path in objects:
        if re.fullmatch(service + r"/char[0-9a-fA-F]+", path):
            char = values(path, "org.bluez.GattCharacteristic1")
            if char["UUID"] == "00002a26-0000-1000-8000-00805f9b34fb":
                if (char["Service"] != service or not isinstance(char["Flags"], list)
                        or "read" not in char["Flags"]):
                    return None
                matches.append(path)
    return matches[0] if len(matches) == 1 else None


def firmware_revision(binding):
    """Read a linked gamepad's optional GATT firmware string on explicit request."""
    if not isinstance(binding, dict) or binding.get("kind") != "bluetooth":
        return None
    adapter, address = binding.get("adapter"), binding.get("address")
    if (not isinstance(adapter, str) or not re.fullmatch(r"hci[0-9]{1,8}", adapter)
            or not isinstance(address, str) or not re.fullmatch(ADDRESS, address)):
        return None
    address = address.upper()
    device = f"/org/bluez/{adapter}/dev_" + address.replace(":", "_")

    def call(signature, *args, timeout=1):
        response = json.loads(_run(*BUS, "--auto-start=no", "--allow-interactive-authorization=no",
                                   "--json=short", "call", "org.bluez", *args, timeout=timeout))
        if response["type"] != signature or len(response["data"]) != 1:
            raise ValueError("Unexpected BlueZ response")
        return response["data"][0]

    def locate():
        objects = call("a{oa{sa{sv}}}", "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
        return _firmware_path(objects, device, address)

    try:
        path = locate()
        if path is None:
            return None
        raw = call("ay", path, "org.bluez.GattCharacteristic1", "ReadValue", "a{sv}", "0", timeout=2)
        if not isinstance(raw, list) or not 1 <= len(raw) <= 64 or any(type(b) is not int for b in raw):
            return None
        revision = bytes(raw).decode("ascii").rstrip("\0").strip(" ")
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+ -]{0,47}", revision)
                or not re.search(r"[1-9]", revision)):
            return None
        return revision if locate() == path else None
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        return None


def _usb_adapter(adapter):
    """Match a BlueZ radio to its real USB ancestor, never its name/order."""
    if not re.fullmatch(r"hci[0-9]+", adapter):
        return {}
    try:
        node = (ADAPTERS / adapter / "device").resolve(strict=True)
        for parent in (node, *node.parents):
            if usb.PORT.fullmatch(parent.name):
                identity = usb.device_id(parent)
                if usb.USB_ID.fullmatch(identity):
                    return {"usb_port": parent.name, "usb_id": identity}
    except OSError:
        pass  # A disconnected or non-USB radio must remain a read-only row.
    return {}


def _wake_allowed(path):
    """Some BlueZ versions and controllers expose no wake permission."""
    try:
        value = _properties(path, DEVICE, "WakeAllowed")["WakeAllowed"]
    except RuntimeError:
        return None
    return value if type(value) is bool else None


def _set_wake_allowed(path, enabled):
    try:
        _run(*BUS, "--timeout=5s", "set-property", "org.bluez", path, DEVICE,
             "WakeAllowed", "b", "true" if enabled else "false")
    except RuntimeError as exc:
        raise RuntimeError(f"BlueZ could not change the controller’s wake permission. {exc}") from exc


def connected_controllers():
    """Read connected controllers on every adapter without starting discovery."""
    devices = []
    adapters = {}
    paths = _paths()
    for path in paths:
        match = re.fullmatch(rf"/org/bluez/(hci[0-9]+)/dev_(?:[0-9A-Fa-f]{{2}}_){{5}}[0-9A-Fa-f]{{2}}", path)
        if not match:
            continue
        try:
            device = _device(path)
            if device["connected"] and _is_controller(path):
                allowed = _wake_allowed(path)
                # Do not present a stale cached device if it disconnected
                # during the optional category or wake queries.
                if _properties(path, DEVICE, "Connected")["Connected"]:
                    adapter = match[1]
                    if adapter not in adapters:
                        adapters[adapter] = _usb_adapter(adapter)
                    devices.append({**device, "adapter": adapter, "wake_allowed": allowed, **adapters[adapter]})
        except RuntimeError:
            if path in _paths():
                raise
    return sorted(devices, key=lambda device: (device["name"], device["adapter"], device["address"]))


@contextmanager
def _discovery(adapter, seconds):
    """Hold an active BlueZ discovery session while reading or pairing LE devices."""
    if not _properties(adapter, ADAPTER, "Powered")["Powered"]:
        raise RuntimeError("Turn Bluetooth on in desktop settings and try again.")
    try:
        scan = subprocess.Popen(
            ["bluetoothctl", "--timeout", str(seconds + 5), "scan", "on"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Missing bluetoothctl. Run 8bitdo-linux deps --features bluetooth --apply.") from exc
    try:
        deadline = time.monotonic() + 4
        while not _properties(adapter, ADAPTER, "Discovering")["Discovering"]:
            if scan.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("Discovery failed. Check bluetoothctl show and rfkill list.")
            time.sleep(0.2)
        yield
    finally:
        # Closing only this client releases its discovery session. Other clients
        # can continue scanning without a global StopDiscovery or power change.
        if scan.poll() is None:
            scan.terminate()
            try:
                scan.wait(timeout=2)
            except subprocess.TimeoutExpired:
                scan.kill()
                scan.wait()


def _status(device):
    state = ", ".join(f"{k}={'yes' if device[k] else 'no'}"
                      for k in ("paired", "connected", "trusted"))
    return f"{device['address']}  {device['name']}  ({state})"


def _list(args):
    if args.action == "scan" and not 1 <= args.seconds <= 60:
        raise ValueError("--seconds must be between 1 and 60.")
    adapter = _adapter()
    if args.action == "scan":
        if not args.json:
            print("Put your controller in pairing mode. Scanning for "
                  f"{args.seconds} seconds on {adapter.rsplit('/', 1)[-1]}…", flush=True)
        with _discovery(adapter, args.seconds):
            time.sleep(args.seconds)
            devices = [d for _, d in _devices(adapter)]
    else:
        devices = [d for _, d in _devices(adapter)]
    devices.sort(key=lambda d: ("8bitdo" not in d["name"].lower(), d["name"], d["address"]))
    if args.json:
        print(json.dumps(devices))
    elif devices:
        print("Known devices, including cached entries. Confirm your controller's address.")
        for device in devices:
            print(_status(device))
    else:
        print("No known devices. Put the controller in pairing mode and run bluetooth scan.")
    return 0


def _apply(path, operation, field, timeout):
    # Device1.Pair uses the desktop pairing agent. Keep pairing, connecting
    # and setting trust separate regardless of bluetoothctl version.
    if operation == "Trust":
        request = ("set-property", "org.bluez", path, DEVICE, "Trusted", "b", "true")
    else:
        request = ("call", "org.bluez", path, DEVICE, operation)
    error = None
    try:
        _run(*BUS, f"--timeout={timeout}s", *request, timeout=timeout + 2)
    except RuntimeError as exc:
        error = exc
    # The desktop may have completed a concurrent action, or BlueZ may
    # still be publishing state changes. Check the actual property.
    deadline = time.monotonic() + 3
    while True:
        device = _device(path)
        if device[field]:
            return device
        if time.monotonic() >= deadline:
            detail = error or f"BlueZ did not report {field}."
            raise RuntimeError(f"{operation} failed. {detail}") from error
        time.sleep(0.3)


def _find(adapter, address):
    return next(((p, d) for p, d in _devices(adapter) if d["address"] == address), None)


def _connect(args):
    if not re.fullmatch(ADDRESS, args.address):
        raise ValueError("Specify one Bluetooth address in the form AA:BB:CC:DD:EE:FF.")
    address = args.address.upper()
    adapter = _adapter()
    target = _find(adapter, address)
    if target and target[1]["paired"] and target[1]["connected"]:
        path, state = target
    else:
        with _discovery(adapter, 100):
            time.sleep(2)  # Allow fresh LE advertisements to arrive.
            # BlueZ can evict unpaired devices between scan and pair. Resolve
            # the requested address again while our discovery session is live.
            deadline = time.monotonic() + 6
            while True:
                target = _find(adapter, address)
                if target:
                    path, state = target
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError("Unknown address. Run bluetooth scan and select a listed device.")
                time.sleep(0.6)
            print(_status(state), flush=True)
            if not state["paired"]:
                if args.action == "connect":
                    raise RuntimeError("This device is unpaired. Use bluetooth pair with its address first.")
                print("Pairing. Confirm any prompt in your desktop Bluetooth settings.", flush=True)
                state = _apply(path, "Pair", "paired", 55)
            if not state["connected"]:
                state = _apply(path, "Connect", "connected", 20)
    if args.trust and not state["trusted"]:
        state = _apply(path, "Trust", "trusted", 5)
    if not state["connected"] or not state["paired"]:
        raise RuntimeError(f"Connection did not persist. {_status(state)}")
    print(_status(state))
    return 0


def register(subparsers):
    parser = subparsers.add_parser("bluetooth", help="Discover and connect with BlueZ")
    actions = parser.add_subparsers(dest="action", required=True)
    for action, help_text in (("list", "Show known devices"), ("scan", "Discover nearby devices")):
        command = actions.add_parser(action, help=help_text)
        command.add_argument("--json", action="store_true", help="Print a JSON array")
        if action == "scan":
            command.add_argument("--seconds", type=int, default=10, help="Scan duration, 1–60")
        command.set_defaults(handler=_list)
    for action, help_text in (("pair", "Pair and connect"), ("connect", "Reconnect a paired device")):
        command = actions.add_parser(action, help=help_text)
        command.add_argument("address", help="Address from bluetooth scan")
        command.add_argument("--trust", action="store_true", help="Also persist trust in BlueZ")
        command.set_defaults(handler=_connect)
