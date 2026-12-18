"""Route one verified physical Pro 3 gamepad to an Xbox-compatible uinput pad."""
from contextlib import ExitStack, closing, contextmanager
import inspect
import os
from pathlib import Path
import re
import select
import stat
import time

from . import APP_NAME, pro3_test, usb

# Linux input-event-codes.h. Keep the optional evdev import out of app startup.
SYN, KEY, ABS = 0, 1, 3
REPORT, DROPPED = 0, 3
A, B, X, Y = 0x130, 0x131, 0x133, 0x134
HOME = 0x13c
BUTTONS = (A, B, X, Y, 0x136, 0x137, 0x13a, 0x13b, HOME, 0x13d, 0x13e)
STICKS_AND_HAT = (0, 1, 3, 4, 16, 17)
TRIGGERS = {0x138: 2, 0x139: 5}  # BTN_TL2/TR2 to ABS_Z/RZ
CHORDS = {B: "suspend", X: "refresh"}


def _evdev():
    try:
        import evdev
    except ImportError as exc:
        raise RuntimeError("Install python-evdev for Pro 3 layouts and check again.") from exc
    return evdev


def _source(node, pad, port, identity):
    # Recheck the open descriptor. Event numbers can be reused after unplugging.
    entry = usb.INPUT / Path(node).name
    opened = os.fstat(pad.fd)
    info = pad.info
    if (not stat.S_ISCHR(opened.st_mode)
            or usb._read(entry / "dev") != f"{os.major(opened.st_rdev)}:{os.minor(opened.st_rdev)}"
            or info.bustype != 3 or f"{info.vendor:04x}:{info.product:04x}" != identity):
        raise ValueError("The selected USB gamepad changed. Reconnect and check again.")
    # Match the driver on this input's path, never another interface on the dock.
    driver = None
    for parent in (entry / "device").resolve(strict=True).parents:
        if usb.PORT.fullmatch(parent.name):
            if (parent.name == port and usb.device_id(parent) == identity
                    and usb._read(parent / "product").casefold() == "8bitdo pro 3 receiver"
                    and driver in ("xpad", "nintendo")):
                return driver
            break
        if not driver and (parent / "driver").is_symlink():
            driver = (parent / "driver").resolve(strict=True).name
    raise ValueError("Select a physical gamepad on this USB port using xpad or hid-nintendo.")


def _capabilities(pad, source):
    caps = pad.capabilities()
    keys = set(caps.get(KEY, ()))
    axes = dict(caps.get(ABS, ()))
    # Additional gamepad, D-pad, grip and BTN_TRIGGER_HAPPY buttons may
    # exist. Never grab a keyboard or advertise extra keys to the desktop.
    if (not keys.issuperset(BUTTONS) or not set(STICKS_AND_HAT).issubset(axes)
            or any(not (0x130 <= code <= 0x13f or 0x220 <= code <= 0x227
                        or 0x2c0 <= code <= 0x2e7) for code in keys)):
        raise ValueError("Expected a gamepad with Home, four face buttons, two sticks and a D-pad.")
    # Preserve the driver's analog ranges. Switch triggers are digital.
    output = {axis: axes[axis] for axis in STICKS_AND_HAT}
    if source == "nintendo" and keys.issuperset(TRIGGERS):
        output.update({axis: (0, 0, 255, 0, 0, 0) for axis in TRIGGERS.values()})
    elif source == "xpad" and axes.keys() >= set(TRIGGERS.values()):
        output.update({axis: axes[axis] for axis in TRIGGERS.values()})
    else:
        raise ValueError("Unrecognized Pro 3 trigger mapping.")
    return {KEY: BUTTONS, ABS: sorted(output.items())}


@contextmanager
def _physical(node, port, identity):
    if not re.fullmatch(r"/dev/input/event[0-9]+", node) or Path(node).is_symlink():
        raise ValueError("Choose a physical Linux gamepad input.")
    evdev = _evdev()
    # Older python-evdev uses its default open mode. Never write to this pad.
    options = {"readonly": True} if "readonly" in inspect.signature(evdev.InputDevice).parameters else {}
    try:
        device = evdev.InputDevice(node, **options)
    except PermissionError as exc:
        raise RuntimeError(
            f"PudgyPad cannot read {node}. On the PC's active desktop, reconnect the receiver, "
            "choose Look again and select it again. If access is still denied, check the gamepad permissions."
        ) from exc
    with closing(device) as pad:
        source = _source(node, pad, port, identity)
        caps = _capabilities(pad, source)
        if not os.access("/dev/uinput", os.W_OK):
            raise RuntimeError("The desktop user needs access to /dev/uinput to create a virtual gamepad.")
        yield evdev, pad, source, caps


def probe(node, port, identity):
    """Check access and capabilities without grabbing input or creating a pad."""
    with _physical(node, port, identity) as (_, _, source, _):
        return source


class _Relay:
    def __init__(self, source, layout, output, action, held):
        # Physical bottom, right, left, top. xpad reports BTN_X (BTN_NORTH)
        # on the LEFT. hid-nintendo's procon_button_mappings puts it on top.
        physical = (A, B, X, Y) if source == "xpad" else (A, B, Y, X)
        logical = (A, B, X, Y) if layout == "xinput" else (B, A, Y, X)
        self.mapping = dict(zip(physical, logical))
        self.triggers = TRIGGERS if source == "nintendo" else {}
        self.output = output
        self.action = action
        self.held = set(held)
        self.suppressed = set(held)
        self.home = None
        self.test = pro3_test.Window()
        self.test_home = None
        self.armed = time.time()

    def event(self, event):
        kind, code, value = event.type, event.code, event.value
        if kind == SYN and code == DROPPED:
            raise OSError("Lost gamepad events. Reconnect before using shortcuts.")
        if kind == SYN and code == REPORT:
            self.output.syn()
        elif kind == ABS and (code in STICKS_AND_HAT or
                              (not self.triggers and code in TRIGGERS.values())):
            self.output.write(ABS, code, value)
        elif kind == KEY and value in (0, 1) and (code in self.held) != bool(value):
            self._button(code, value, event.timestamp())

    def _button(self, code, value, stamp):
        button = self.mapping.get(code, code)
        # Latch the decision on Home-down. Release and any chord stay
        # suppressed even if the countdown ends between the two events.
        if code == HOME and value and self.test.masks(stamp):
            if not self.held:
                self.test_home = stamp
            self.held.add(HOME)
            self.suppressed.add(HOME)
            return
        if self.test_home is not None and (value or code == HOME):
            if code == HOME or button in CHORDS:
                self.test.observe("home" if code == HOME else CHORDS[button], self.test_home, stamp)
            self.test_home = None
        if value:
            if code == HOME and not self.held:
                self.home = stamp
            self.held.add(code)
        else:
            self.held.remove(code)
            if code in self.suppressed:
                self.suppressed.remove(code)
                return

        if code != HOME and button in CHORDS and HOME in self.suppressed and value:
            self.suppressed.add(code)
            return
        if self.home is not None:
            # Delay Guide until we know whether the user is pressing a chord.
            if code == HOME and value:
                return
            fresh = (self.armed <= self.home <= stamp <= self.home + 3
                     and 0 <= time.time() - stamp <= 1)
            self.home = None
            if button in CHORDS:
                self.suppressed.update((HOME, code))
                if fresh:
                    self.action(CHORDS[button])
                return
            self.output.write(KEY, HOME, 1)
            self.output.syn()
            if code == HOME and fresh:
                self.action("home")
        if button in BUTTONS:
            self.output.write(KEY, button, value)
        elif code in self.triggers:
            self.output.write(ABS, self.triggers[code], value * 255)


def run(node, port, identity, layout, action, ready, keep_running, can_test=None):
    """Hold the physical input only while its replacement is usable."""
    if layout not in ("switch", "xinput"):
        raise ValueError("Choose the Switch Pro or XInput button layout.")
    with _physical(node, port, identity) as (evdev, pad, source, caps):
        try:
            virtual = evdev.UInput(caps, name=f"{APP_NAME} Pro 3", vendor=0x045e, product=0x028e,
                                   version=0x0114, bustype=3, phys="button-buddy/" + port, max_effects=0)
        except evdev.UInputError as exc:
            raise RuntimeError(f"Could not create the virtual gamepad. {exc}") from exc
        with closing(virtual):
            if virtual.device is None or _source(node, pad, port, identity) != source:
                raise RuntimeError("The gamepad changed or its virtual input is unavailable.")
            if not keep_running():
                return
            with ExitStack() as grabbed:
                pad.grab()
                grabbed.callback(pad.ungrab)
                relay = _Relay(source, layout, virtual, action, pad.active_keys())
                for axis, _ in caps[ABS]:
                    if axis not in relay.triggers.values():
                        virtual.write(ABS, axis, pad.absinfo(axis).value)
                virtual.syn()
                listener = grabbed.enter_context(pro3_test.listen(node, port, identity, layout)) if can_test else None
                readers = [pad.fd, listener] if listener else [pad.fd]
                ready()
                check = time.monotonic() + 1
                while True:
                    readable, _, _ = select.select(readers, [], [], max(0, check - time.monotonic()))
                    if time.monotonic() >= check:
                        if not keep_running():
                            return
                        check = time.monotonic() + 1
                    if readable and (listener is None or pad.fd in readable):
                        for event in pad.read():
                            relay.event(event)
                    if listener and listener in readable:
                        relay.test.serve(listener, not relay.held and can_test())
