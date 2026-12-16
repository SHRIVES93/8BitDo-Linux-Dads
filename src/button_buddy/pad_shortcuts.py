"""Optional held shortcuts on linked physical pads while Linux is awake."""
import os
import subprocess
import threading
import time

from . import config, controller_profiles, guide_button as js, session, steam

# Linux input-event-codes.h. A/B are XInput positions (south/east).
SELECT, START, A, B = 0x13A, 0x13B, 0x130, 0x131
COMBOS = {"start-select": (START, SELECT), "select-b": (SELECT, B),
          "select-a": (SELECT, A), "start-select-b": (START, SELECT, B)}
ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)
_reset = threading.Event()


def reset():
    """Discard outstanding holds and buffered input on both logind sleep edges."""
    _reset.set()


def _clock():
    # Includes time asleep, so a stalled reader also discards pre-suspend input.
    return time.clock_gettime(time.CLOCK_BOOTTIME)


class _Pad:
    def __init__(self, device, selection):
        self.selection = selection
        self.fd, mapping = js.open_mapped(*device)
        self.actions = {}
        for action, combo in selection["shortcuts"].items():
            codes = COMBOS.get(combo)
            if (codes and (action == "sleep") == (combo == "start-select-b")
                    and all(mapping.count(code) == 1 for code in codes)):
                self.actions[frozenset(mapping.index(code) for code in codes)] = action
        self.held = set()
        self.since = None
        self.armed = False

    def close(self):
        os.close(self.fd)

    def _packet(self, value, kind, number):
        if kind & js.INITIAL:
            # Also sent on queue overflow. Require a fresh press from neutral.
            self.armed = False
            self.since = None
        if kind & ~js.INITIAL != js.BUTTON:
            return
        self.since = None
        if value == 1:
            if not self.held and kind == js.BUTTON:
                self.armed = True
            self.held.add(number)
        else:
            # Releasing part of a three-button chord must never start a
            # two-button shortcut with the buttons still down.
            self.armed = False
            self.held.discard(number)

    def ready(self, now):
        # Drain queued releases before deciding whether a hold is complete.
        for _ in range(8):
            try:
                data = os.read(self.fd, js.EVENT.size * 64)
            except BlockingIOError:
                break
            if not data or len(data) % js.EVENT.size:
                raise OSError("Lost joystick input.")
            for _, value, kind, number in js.EVENT.iter_unpack(data):
                self._packet(value, kind, number)
        else:
            raise OSError("Joystick input fell behind.")
        action = self.actions.get(frozenset(self.held))
        if self.armed and action:
            if self.since is None:
                self.since = now
            if now - self.since >= (4 if action == "sleep" else 2):
                return action
        return None


def _device(profile):
    from .controller_wake import gamepads

    matches = gamepads(profile["binding"])
    return next(iter(matches.items())) if len(matches) == 1 else None


def _sync(opened, previous):
    """Only check file metadata while idle. An unplug invalidates the js fd."""
    try:
        info = controller_profiles.path().lstat()
        stamp = (info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns)
    except FileNotFoundError:
        stamp = ()
    if previous == stamp:
        return stamp

    enabled = [p for p in controller_profiles.load()
               if p["binding"] and p.get("shortcuts", controller_profiles.DISABLED) != controller_profiles.DISABLED]
    for device, pad in list(opened.items()):
        if pad.selection not in enabled:
            opened.pop(device).close()
    for profile in enabled:
        if any(pad.selection == profile for pad in opened.values()):
            continue
        try:
            device = _device(profile)
            if device and device not in opened:
                opened[device] = _Pad(device, profile)
        except ERRORS:
            continue
    # Retry only while an enabled controller is missing or unavailable.
    return stamp if len(enabled) == len(opened) else None


def _perform(action):
    if action == "steam":
        steam.big_picture(config.load())
    elif action == "refresh":
        session.controller_refresh(manual=True)
    elif action == "sleep":
        subprocess.run(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)


def _dispatch(device, pad, action, now, stop):
    """Slow session checks can race a release, profile edit or suspend."""
    session.update_environment()
    if (not session.active_desktop() or pad.selection not in controller_profiles.load()
            or _device(pad.selection) != device):
        return
    if _clock() - now >= 1 or pad.ready(_clock()) != action or stop.is_set() or _reset.is_set():
        return
    try:
        _perform(action)
    except ERRORS:
        print(f"Controller shortcut failed ({action}). Check your desktop setup.", flush=True)


def _watch(stop):
    opened = {}
    stamp = None
    next_scan = last = 0
    try:
        while not stop.is_set():
            now = _clock()
            if _reset.is_set() or (opened and now - last > 1):
                _reset.clear()
                for pad in opened.values():
                    pad.close()
                opened.clear()
                stamp = None
                next_scan = 0
            last = now
            if now >= next_scan:
                next_scan = now + 2
                try:
                    stamp = _sync(opened, stamp)
                except ERRORS:
                    reset()
                    stop.wait(2)
                    continue
            for device, pad in list(opened.items()):
                try:
                    action = pad.ready(_clock())
                    if action:
                        _dispatch(device, pad, action, now, stop)
                        # Reopen from a fresh baseline after a blocking operation.
                        reset()
                        break
                except ERRORS:
                    opened.pop(device).close()
                    stamp = None
            stop.wait(0.05 if opened else 2)
    finally:
        for pad in opened.values():
            pad.close()


def start():
    """Watch in the existing user service, independent of the browser tab."""
    stop = threading.Event()
    if os.geteuid() != 0:
        threading.Thread(target=_watch, args=(stop,), daemon=True, name="pad-shortcuts").start()
    return stop
