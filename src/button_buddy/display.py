"""KDE display recovery for a logged-in user session."""
from contextlib import contextmanager
import fcntl
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from .config import MODE, WARNING


_NAME = re.compile(r"[A-Za-z0-9_-]+")


def _doctor(*args):
    try:
        result = subprocess.run(
            ["kscreen-doctor", *args], capture_output=True, text=True,
            errors="replace", timeout=4, stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Missing kscreen-doctor. Run 8bitdo-linux deps --features display --apply.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"kscreen-doctor timed out on {args[0]}") from exc

    # KScreen can report configuration and DPMS failures with exit status zero.
    log = (result.stderr + "\n" + result.stdout).strip()
    errors = ("applying config failed", "dpms not supported", "dpms is only supported",
              "--dpms argument not understood")
    if result.returncode or any(message in log.lower() for message in errors):
        raise RuntimeError(f"kscreen-doctor {args[0]} failed. {log[-400:]}")
    return result.stdout


def _timing(mode):
    size = mode["size"]
    width, height, hz = size["width"], size["height"], mode["refreshRate"]
    if (type(width) is not int or type(height) is not int or min(width, height) < 1
            or not math.isfinite(hz) or hz <= 0):
        raise ValueError("KScreen returned an invalid mode.")
    return f"{width}x{height}@{hz:.2f}"


def snapshot() -> dict[str, tuple[str, dict[str, str]]]:
    """Map active connector names to (current mode ID, ID-to-timing mapping)."""
    active = {}
    try:
        records = json.loads(_doctor("--json"))["outputs"]
        if not isinstance(records, list):
            raise TypeError
        for item in records:
            # New KScreen omits enabled for outputs which cannot be disabled.
            if item["connected"] is not True or item.get("enabled", True) is not True:
                continue
            name, current = item["name"], str(item["currentModeId"])
            modes = {str(mode["id"]): _timing(mode) for mode in item["modes"]}
            if (not _NAME.fullmatch(name) or name in active or current not in modes
                    or len(modes) != len(item["modes"])
                    or not all(_NAME.fullmatch(mid) for mid in modes)):
                raise ValueError("KScreen returned ambiguous output or mode IDs.")
            active[name] = (current, modes)
    except (KeyError, TypeError, OverflowError, json.JSONDecodeError) as exc:
        raise RuntimeError("Cannot read KScreen output data. Check kscreen-doctor --json.") from exc
    return active


def outputs() -> dict[str, dict[str, str]]:
    return {name: modes for name, (_, modes) in snapshot().items()}


def _read_output(name):
    try:
        return snapshot()[name]
    except KeyError as exc:
        raise ValueError(f"No active output named {name!r}. Run 8bitdo-linux display list.") from exc


def _mode_id(modes, query):
    if query in modes:
        return query
    if re.fullmatch(MODE, query):
        dimensions, hz = query.split("@")
        label = f"{dimensions}@{float(hz):.2f}"
        matches = [mid for mid, timing in modes.items() if timing == label]
        if len(matches) == 1:
            return matches[0]
    raise ValueError(f"Missing or ambiguous mode {query!r}. Check 8bitdo-linux display list.")


def _restore(output, original, timing):
    # Re-read after the modeset. Hotplug can renumber KScreen mode IDs.
    for attempt in range(2):
        try:
            current, modes = _read_output(output)
            target = original if modes.get(original) == timing else _mode_id(modes, timing)
            if current != target:
                _doctor(f"output.{output}.mode.{target}")
                current, modes = _read_output(output)
                if current != target or modes.get(current) != timing:
                    raise RuntimeError("KScreen still reports a different mode.")
            return
        except (ValueError, RuntimeError, OSError) as exc:
            if attempt:
                raise RuntimeError(
                    f"Could not confirm restoration of {output} to {timing}. "
                    f"Check KDE Display Configuration. {exc}"
                ) from exc
            time.sleep(0.5)


@contextmanager
def _display_lock():
    """Serialize display requests from the shortcut and resume listener."""
    lockdir = Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache")
    lockdir.mkdir(mode=0o700, exist_ok=True)
    with (lockdir / "8bitdo-linux-display.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("A display action is already running.") from exc
        yield


@contextmanager
def _defer_signals():
    """Delay normal stop signals until display restoration finishes."""
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {
        signal.SIGHUP, signal.SIGINT, signal.SIGTERM, signal.SIGQUIT,
    })
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def cycle(output, temporary, *, apply=False, expected=""):
    """Preview a temporary modeset or run it with a bounded restore window."""
    with _display_lock():
        original, modes = _read_output(output)
        if expected and _mode_id(modes, expected) != original:
            raise ValueError(f"{output} is at {modes[original]}, expected {expected}. Skipping cycle.")
        target = _mode_id(modes, temporary)
        if modes[target] == modes[original]:
            raise ValueError("Choose a temporary timing different from the active one.")
        print(WARNING, file=sys.stderr)
        print(f"{output}  {modes[original]} → {modes[target]} for 2s → {modes[original]}", flush=True)
        if not apply:
            print("Preview only. Pass --apply to change modes.")
            return

        with _defer_signals():
            try:
                _doctor(f"output.{output}.mode.{target}")
                time.sleep(2)
                now, available = _read_output(output)
                if available[now] != modes[target]:
                    raise RuntimeError("KScreen did not apply the temporary mode.")
            finally:
                _restore(output, original, modes[original])


def _require_wayland():
    if not os.environ.get("WAYLAND_DISPLAY"):
        raise RuntimeError("Display power control needs a KDE Wayland session with WAYLAND_DISPLAY set.")


def wake():
    """Request DPMS on for all screens without disabling any output."""
    _require_wayland()
    with _display_lock():
        _doctor("--dpms", "on")
    print("Requested display power on for all screens.")


def _power_on():
    for attempt in range(2):
        try:
            _doctor("--dpms", "on")
            return
        except (RuntimeError, OSError) as exc:
            if attempt:
                raise RuntimeError(
                    f"Could not turn screens back on. Run kscreen-doctor --dpms on "
                    f"in your Plasma session. {exc}"
                ) from exc
            time.sleep(0.5)


def dpms_refresh(*, apply=False):
    """Repeat the CachyOS TV shortcut without switching display modes."""
    print("All screens: DPMS off for 2 seconds, then on. No resolution change requested.", flush=True)
    if not apply:
        print("Preview only. Pass --apply to refresh all screens.")
        return
    _require_wayland()
    with _display_lock(), _defer_signals():
        try:
            _doctor("--dpms", "off")
            time.sleep(2)
        finally:
            # A timeout can occur after the compositor has already blanked the screens.
            _power_on()
    print("Requested display power on for all screens.", flush=True)


def refresh(config):
    """Apply only the actions explicitly enabled by the user's settings."""
    if config.get("REFRESH_DISPLAY_DPMS") == "1":
        dpms_refresh(apply=True)
        return
    if config.get("WAKE_DISPLAY") == "1":
        wake()
    if config.get("REFRESH_DISPLAY_MODE") == "1":
        cycle(config.get("KSCREEN_OUTPUT", ""), config.get("KSCREEN_TEMP_MODE", ""),
              apply=True, expected=config.get("KSCREEN_RETURN_MODE", ""))


def diagnose():
    """Only inspect the local HDMI path when the user requests a check."""
    from . import display_diagnostics
    return display_diagnostics.report()


def _command(args):
    if args.action == "diagnose":
        print(diagnose()["summary"])
    elif args.action == "wake":
        wake()
    elif args.action == "refresh":
        dpms_refresh(apply=args.apply)
    elif args.action == "cycle":
        cycle(args.output, args.mode, apply=args.apply)
    else:
        active = snapshot()
        if not active:
            print("KScreen reports no active outputs.")
        for name, (current, modes) in active.items():
            print(f"{name}  {modes[current]}  (* current)")
            for mid, timing in modes.items():
                print(f"  {'*' if mid == current else ' '} {mid:>4}  {timing}")
    return 0


def register(subparsers):
    parser = subparsers.add_parser("display", help="inspect and recover KDE displays")
    parser.set_defaults(handler=_command)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="list active outputs and mode IDs")
    actions.add_parser("diagnose", help="read HDMI state and recent local display and audio events")
    actions.add_parser("wake", help="request DPMS on for all screens on Wayland")
    refresh_action = actions.add_parser("refresh", help="preview a two-second DPMS refresh on Plasma Wayland")
    refresh_action.add_argument("--apply", action="store_true", help="turn all screens off for two seconds, then on")
    change = actions.add_parser("cycle", help="preview a two-second mode change", description=WARNING)
    change.add_argument("output", help="active connector name, e.g. HDMI-A-1")
    change.add_argument("mode", help="temporary timing like 1920x1080@60 or mode ID")
    change.add_argument("--apply", action="store_true", help="switch modes and restore the original")
