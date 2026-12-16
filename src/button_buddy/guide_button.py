"""Read standalone Guide taps from a selected Linux joystick without grabbing it."""
import fcntl
import os
from pathlib import Path
import re
import struct
import time

# Linux uapi joystick.h and input-event-codes.h. The joystick button index
# depends on the controller. Resolve it from the kernel map on every connection.
BUTTON_MAP = struct.Struct("=512H")
JSIOCGBTNMAP = 0x84006A34
BTN_MODE = 0x13C
EVENT = struct.Struct("=IhBB")
BUTTON = 0x01
INITIAL = 0x80


def open_mapped(path, node):
    """Open one current joystick read-only, without claiming it from Steam."""
    if not re.fullmatch(r"js[0-9]+", node):
        raise ValueError("Invalid joystick node.")
    fd = os.open("/dev/input/" + node, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        # A controller may have unplugged and its js number been reused.
        device = Path("/sys/class/input", node, "device").resolve(strict=True)
        if str(device) != "/sys" + path:
            raise OSError("The joystick changed. Recheck your controller.")
        mapping = BUTTON_MAP.unpack(fcntl.ioctl(fd, JSIOCGBTNMAP, bytes(BUTTON_MAP.size)))
        return fd, mapping[:256]
    except BaseException:
        os.close(fd)
        raise


class Joystick:
    def __init__(self, path, node):
        self.fd, mapping = open_mapped(path, node)
        if BTN_MODE not in mapping:
            self.close()
            raise ValueError("This input does not report the Xbox/Guide/Home button.")
        self.guide = mapping.index(BTN_MODE)
        self.held = set()
        self.solo = False

    def close(self):
        os.close(self.fd)

    def tapped(self):
        try:
            data = os.read(self.fd, EVENT.size * 64)
        except BlockingIOError:
            return False
        if not data or len(data) % EVENT.size:
            raise OSError("Lost joystick input.")
        for _, value, kind, number in EVENT.iter_unpack(data):
            if kind & INITIAL:
                # Includes power-on state and queue resync after overflow.
                self.solo = False
            if kind & ~INITIAL != BUTTON:
                continue
            if value == 1:
                if number != self.guide:
                    self.solo = False
                elif number not in self.held:
                    self.solo = not self.held and kind == BUTTON
                self.held.add(number)
            elif value == 0:
                self.held.discard(number)
                if number == self.guide and self.solo:
                    self.solo = False
                    return True
        return False


def watch(discover, refresh):
    """Arm at login and on each new physical input. Release the handle after use."""
    opened, done, warned = {}, set(), set()
    try:
        while True:
            devices = discover()
            done.intersection_update(devices)
            warned.intersection_update(devices)
            for path in opened.keys() - devices.keys():
                opened.pop(path).close()
            for path, node in devices.items():
                if path in done:
                    continue
                try:
                    if path not in opened:
                        opened[path] = Joystick(path, node)
                    tapped = opened[path].tapped()
                except (OSError, ValueError) as exc:
                    if path in opened:
                        opened.pop(path).close()
                    if path not in warned:
                        print(f"Waiting for usable Xbox/Guide/Home input. {exc}", flush=True)
                        warned.add(path)
                    continue
                if tapped and refresh():
                    done.add(path)
                    opened.pop(path).close()
            time.sleep(0.1 if opened else 0.25)
    finally:
        for joystick in opened.values():
            joystick.close()
