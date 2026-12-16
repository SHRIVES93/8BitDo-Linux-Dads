"""Correlate a real suspend with a fresh input on an opted-in connection."""
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys
import time

from . import bluetooth, controller_profiles, reconnect, usb

WINDOW = 15
SETTLE = 1


def _radio_connected(binding):
    # BlueZ userspace HID nodes live under /devices/virtual/misc/uhid. Their
    # path alone doesn't identify the HCI adapter. Ask only about this address.
    path = "/org/bluez/{}/dev_{}".format(binding["adapter"], binding["address"].replace(":", "_"))
    try:
        return bluetooth._run(*bluetooth.BUS, "get-property", "org.bluez", path,
                              bluetooth.DEVICE, "Connected", timeout=0.5).strip() == "b true"
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return False


def _inputs(binding, *, require_js, verify_radio=True):
    """Linux input identities survive js number reuse and exclude Steam's uinput."""
    wireless = binding["kind"] == "bluetooth"
    matches = {}
    for block in reconnect.INPUTS.read_text(errors="replace").split("\n\n"):
        header = re.match(r"I: Bus=([0-9a-fA-F]{4}) ", block)
        path = re.search(r"^S: Sysfs=(/devices/[^\n]+/input[0-9]+)$", block, re.M)
        handlers = re.search(r"^H: Handlers=(.*)$", block, re.M)
        if not (header and path and handlers):
            continue
        joystick = re.search(r"\bjs[0-9]+\b", handlers[1])
        if not joystick:
            # Systems without joydev can still wake through a physical evdev pad.
            keys = re.search(r"^B: KEY=([0-9a-fA-F ]+)$", block, re.M)
            if require_js or not keys or not _gamepad_key(path[1]):
                continue
        if wireless:
            uniq = re.search(r"^U: Uniq=(.+)$", block, re.M)
            if (header[1] != "0005" or not uniq or uniq[1].upper() != binding["address"]
                    or "/virtual/" in path[1] and "/virtual/misc/uhid/" not in path[1]):
                continue
            radio = re.search(r"/bluetooth/(hci[0-9]+)/", path[1])
            if radio and radio[1] != binding["adapter"]:
                continue
        elif (header[1] != "0003" or "/virtual/" in path[1] or "/usb" not in path[1]
              or reconnect._physical_port(path[1]) != binding["port"]
              or usb.device_id(usb.USB / binding["port"]) != binding["id"]):
            continue
        matches[path[1]] = joystick[0] if joystick else None
    if matches and wireless and verify_radio and not _radio_connected(binding):
        return {}
    return matches


def _gamepad_key(path):
    keys = usb._read(Path("/sys" + path) / "capabilities/key").split()
    index, offset = divmod(0x130, sys.maxsize.bit_length() + 1)
    try:
        return len(keys) > index and bool(int(keys[-1 - index], 16) & (1 << offset))
    except ValueError:
        return False


def gamepads(binding):
    return _inputs(binding, require_js=True)


def _elapsed_sleep():
    # CLOCK_MONOTONIC omits suspended time. A canceled logind request still
    # sends PrepareForSleep(false), so observing the signal alone is insufficient.
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()


def selected():
    return {p["id"]: p for p in controller_profiles.load() if p.get("wake_launch")}


def owns_reconnect(identity, port):
    """A matching automatic receiver watcher must not flash the TV twice."""
    return any(p["binding"] == {"kind": "usb", "id": identity, "port": port}
               for p in selected().values())


def _signature(profile):
    return tuple(profile.get(k) for k in ("model_id", "connection_type", "binding"))


@dataclass
class BeforeSleep:
    asleep: float
    profiles: dict
    inputs: dict


def prepare():
    profiles = selected()
    # No D-Bus probes in this short pre-suspend interval. A stale address
    # match can prevent a launch, but never authorize one.
    return BeforeSleep(_elapsed_sleep(), profiles, {
        key: set(_inputs(p["binding"], require_js=False, verify_radio=False))
        for key, p in profiles.items()
    })


def match(before, delay, canceled=None):
    """Return one fresh, stable gamepad, or skip this resume entirely.

    This is correlation, not proof of which device woke the host. Never
    consume a pending press from before sleep or persist a guessed source.
    """
    if not before or _elapsed_sleep() - before.asleep < 0.5:
        return None
    start = time.monotonic()
    resumed = _elapsed_sleep()
    candidates = {key: p for key, p in selected().items()
                  if key in before.profiles and _signature(p) == _signature(before.profiles[key])}
    if not candidates:
        return None
    pending = {}
    while time.monotonic() - start <= max(WINDOW + SETTLE + 0.5, delay + 1):
        for key, profile in candidates.items():
            if (canceled and canceled.is_set()) or _elapsed_sleep() - resumed >= 0.5:
                return None
            if time.monotonic() - start > WINDOW and key not in pending:
                continue
            binding = profile["binding"]
            fresh = set(_inputs(binding, require_js=False)) - before.inputs[key]
            now = time.monotonic()
            if len(fresh) != 1:
                pending.pop(key, None)
                continue
            node = next(iter(fresh))
            if key not in pending or pending[key][0] != node:
                if now - start > WINDOW:
                    pending.pop(key, None)
                    continue
                pending[key] = node, now
            if now - pending[key][1] < SETTLE or now - start < delay:
                continue
            current = selected().get(key)
            if current and _signature(current) == _signature(profile):
                return current
            pending.pop(key, None)
        if not pending and time.monotonic() - start >= WINDOW:
            return None
        time.sleep(0.25)
    return None
