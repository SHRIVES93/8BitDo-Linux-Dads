"""Opt-in, manual HDMI input selection. Never open the bus during discovery."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from . import cec_edid, config, display, shortcut


TTY = Path("/sys/class/tty")
PULSE_VENDOR = "2548"
PULSE_PRODUCTS = ("1001", "1002")
UDEV_RULE = ('SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", '
             f'ATTRS{{idVendor}}=="{PULSE_VENDOR}", ATTRS{{idProduct}}=="{"|".join(PULSE_PRODUCTS)}", '
             'TAG+="uaccess"')
WORKER = Path(__file__).with_name("cec_worker.py")
INSTALL = ("Install the libCEC Python bindings for /usr/bin/python3. "
           "On CachyOS or Arch run sudo pacman -S --needed libcec.")
SETUP = "Run pudgypad cec setup again."


def _adapter():
    # Match the USB parent, not the first serial port or a saved tty number.
    devices = []
    for tty in sorted(TTY.glob("ttyACM*")):
        if not re.fullmatch(r"ttyACM[0-9]+", tty.name):
            continue
        for parent in (tty / "device").resolve().parents:
            if not (parent / "idVendor").is_file():
                continue
            try:
                vendor = (parent / "idVendor").read_text().strip()
                product = (parent / "idProduct").read_text().strip()
            except OSError:
                break
            if vendor == PULSE_VENDOR and product in PULSE_PRODUCTS:
                devices.append((parent.name, Path("/dev") / tty.name))
            break
    if not devices:
        raise RuntimeError("No Pulse-Eight USB-CEC adapter detected. Connect it with a USB data cable.")
    if len(devices) != 1:
        raise RuntimeError("Multiple Pulse-Eight adapters detected. Connect just one.")
    port, node = devices[0]
    if not node.is_char_device():
        raise RuntimeError(f"Waiting for {node}. Reconnect the adapter and try again.")
    if not os.access(node, os.R_OK | os.W_OK):
        raise RuntimeError(
            f"No read/write access to {node}. Try the active local desktop first.\n"
            "To grant local desktop access to Pulse-Eight adapters, review pudgypad cec udev-rule.\n"
            "If you choose to install it, create a new rule, reload and reconnect USB.\n"
            "  pudgypad cec udev-rule | sudo dd of=/etc/udev/rules.d/70-pudgypad-cec.rules conv=excl status=none\n"
            "  sudo udevadm control --reload-rules"
        )
    return port, str(node)


def _worker(*args):
    # Isolate the native extension (and any hangs) from long-running input readers.
    try:
        result = subprocess.run(
            ["/usr/bin/python3", "-I", "-B", str(WORKER), *args],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace",
            timeout=15 if args else 4,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("libCEC timed out. Close other CEC clients and check the adapter.") from exc
    except FileNotFoundError as exc:
        raise RuntimeError(INSTALL) from exc
    if result.returncode:
        message = result.stderr.strip().splitlines()
        raise RuntimeError(message[-1][:300] if args and message else INSTALL)


def _file():
    return config.CONFIG.with_name("cec.json")


def _saved():
    try:
        raw = _file().read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        data = json.loads(raw)
        if (isinstance(data, dict) and set(data) == {"address", "connector", "port"}
                and cec_edid.valid_address(data["address"])
                and isinstance(data["connector"], str)
                and (not data["connector"] or re.fullmatch(r"card[0-9]+-HDMI-A-[0-9]+", data["connector"]))
                and isinstance(data["port"], str) and re.fullmatch(r"[0-9]+-[0-9]+(?:\.[0-9]+)*", data["port"])):
            return data
    except ValueError:
        pass
    raise ValueError("Invalid CEC settings. Run pudgypad cec disable before setting up again.")


def _save(data):
    with config.transaction():
        with tempfile.NamedTemporaryFile(mode="w", dir=config.CONFIG.parent, delete=False) as tmp:
            try:
                json.dump(data, tmp)
                tmp.flush()
                changed = shortcut.upgrade_manual()
                os.replace(tmp.name, _file())
            finally:
                Path(tmp.name).unlink(missing_ok=True)
    if changed:
        print("Updated PudgyPad’s Plasma launcher. Your shortcut keys are unchanged.")


def _check(data, port, routes):
    if port != data["port"]:
        raise RuntimeError("The USB port changed. " + SETUP)
    # Some TVs stop exposing EDID while a different input is selected.
    live = routes.get(data["connector"])
    if live and live.lower() != data["address"].lower():
        raise RuntimeError("The PC HDMI route changed. " + SETUP)


def _status():
    data = _saved()
    print("HDMI Slap is optional and requires a separate Pulse-Eight USB-CEC adapter.")
    print(f"Manual shortcut requests PC input {data['address']}." if data else
          "HDMI Slap is off. The manual shortcut uses the standard screen refresh.")
    routes = cec_edid.addresses()
    for connector, address in routes.items():
        print(f"PC HDMI route from {connector}  {address}")
    if not routes:
        print("No PC HDMI route detected. Setup accepts a known physical address.")
    try:
        _worker()
        print("libCEC Python bindings available.")
        ready = True
    except RuntimeError as exc:
        print(exc)
        ready = False
    port = None
    try:
        port, node = _adapter()
        print(f"Pulse-Eight detected on USB {port} ({node}).")
        if data:
            _check(data, port, routes)
    except RuntimeError as exc:
        print(exc)
    return port if ready else None, routes


def _send(data, *, manual=False):
    with display._display_lock():
        port, node = _adapter()
        _check(data, port, cec_edid.addresses())
        if manual:
            # Plasma can repeat the key while it is held. Do not queue requests.
            folder = Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache")
            last = folder / "pudgypad-cec-last"
            if last.exists() and 0 <= time.time() - last.stat().st_mtime < 2:
                return
            last.touch(mode=0o600)
        _worker(node, data["address"])
    print(f"Sent one Active Source request for {data['address']}. Check the TV for the result.")


def manual_refresh():
    """Dispatch only explicit controller/Plasma gestures. Never retry or blank on CEC failure."""
    try:
        data = _saved()
        if data:
            _send(data, manual=True)
            return 0
    except (OSError, RuntimeError, ValueError) as exc:
        # Pro 3 can continue to its independent Steam request.
        print(f"HDMI Slap failed. {exc}", file=sys.stderr)
        return 1
    display.dpms_refresh(apply=True)
    return 0


def _yes(prompt):
    return input(prompt + " [y/N] ").strip().lower() in ("y", "yes")


def _setup(*, test_only):
    port, routes = _status()
    if not port:
        print("No changes. Once connected, run pudgypad cec setup.")
        return 1
    default = next(iter(routes.values())) if len(routes) == 1 else ""
    print("Use the PC video path, never the adapter’s spare HDMI input.")
    hint = f" [Enter for {default}]" if default else " (for example 2.0.0.0)"
    address = input("PC physical address" + hint + "  ").strip().lower() or default
    if not cec_edid.valid_address(address):
        raise ValueError("Expected a nonzero HDMI physical address such as 2.0.0.0. Nothing sent.")
    matches = [name for name, route in routes.items() if route == address]
    data = {"address": address, "connector": matches[0] if len(matches) == 1 else "", "port": port}
    if not data["connector"]:
        print("Manual route. PudgyPad cannot check this address against one display.")
    print("Turn on HDMI-CEC and leave the PC awake. Disconnect audio equipment prone to loud pops.")
    print("Opening libCEC may update adapter settings. After confirming, switch to another TV input.")
    if not _yes(f"Send one live request for {address} in 8 seconds?"):
        print("Cancelled. Nothing sent or saved.")
        return 0
    print("Switch inputs now. Use the TV remote to return if the test fails.", flush=True)
    time.sleep(8)
    _send(data)
    if test_only or not _yes("Did the PC picture return and stay on the right input?"):
        print("Shortcut settings unchanged.")
        return 0
    print("Manual refresh shortcuts will request this input without blanking the screens.")
    print("Setup can update PudgyPad’s existing Plasma launcher while keeping the same keys.")
    if _yes("Enable HDMI Slap for manual refresh shortcuts?"):
        _save(data)
        print("HDMI Slap enabled. Try your existing shortcut. Run pudgypad cec disable to undo.")
    else:
        print("Shortcut settings unchanged.")
    return 0


def main(args):
    if args.action == "status":
        _status()
        print("Read-only check. No CEC commands sent.")
    elif args.action == "udev-rule":
        print(UDEV_RULE)
    elif args.action == "disable":
        with config.transaction():
            _file().unlink(missing_ok=True)
        print("HDMI Slap is off. Manual shortcuts use the standard screen refresh.")
    elif args.action == "shortcut":
        return manual_refresh()
    else:
        try:
            return _setup(test_only=args.action == "test")
        except EOFError:
            print("Cancelled. Shortcut settings unchanged.")
            return 1
    return 0


def register(commands):
    parser = commands.add_parser("cec", help="optional HDMI Slap with a Pulse-Eight USB-CEC adapter")
    actions = parser.add_subparsers(dest="action", required=True)
    for action, description in (
        ("status", "inspect software, USB and PC HDMI routes without touching the CEC bus"),
        ("udev-rule", "print the optional Pulse-Eight local desktop access rule without installing it"),
        ("setup", "test one input switch and optionally enable it for manual shortcuts"),
        ("test", "try one input switch without saving"),
        ("disable", "restore standard manual screen refresh"),
        ("shortcut", "run the configured manual shortcut now"),
    ):
        actions.add_parser(action, help=description).set_defaults(handler=main)
