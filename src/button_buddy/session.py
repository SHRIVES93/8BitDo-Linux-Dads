"""Per-user logind listener and resume action ordering."""
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time

from . import config, systemd
from .display import refresh
from .process import capture
from .steam import FLATPAK_ID, big_picture

UNIT = "resume-display.service"
STEAM_HOOK = Path("/usr/lib/systemd/system-sleep/steam-bigpicture")
RESUMED = re.compile(r"/org/freedesktop/login1:\s+org\.freedesktop\.login1\.Manager\.PrepareForSleep\s+\(false,?\)")
MONITOR = ["gdbus", "monitor", "--system", "--dest", "org.freedesktop.login1",
           "--object-path", "/org/freedesktop/login1"]


def update_environment():
    # The user manager may have started before graphical login.
    allowed = {"DISPLAY", "WAYLAND_DISPLAY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE",
               "XAUTHORITY", "QT_QPA_PLATFORM"}
    for line in capture("systemctl", "--user", "show-environment").splitlines():
        name, sep, raw = line.partition("=")
        if sep and name in allowed:
            words = shlex.split(raw)
            if len(words) == 1:
                os.environ[name] = words[0]


def active_desktop():
    """Fail closed when the user's shared environment may target another login."""
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        return False
    from . import doctor

    desktops = []
    for line in capture("loginctl", "list-sessions", "--no-legend", "--no-pager").splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[1] != str(os.getuid()):
            continue
        raw = capture("loginctl", "show-session", fields[0],
                              "--property=Active,Remote,Type,Desktop,Display")
        properties = dict(item.split("=", 1) for item in raw.splitlines() if "=" in item)
        if properties.get("Remote") == "no" and properties.get("Type") in ("x11", "wayland"):
            desktops.append(properties)
    if len(desktops) != 1 or desktops[0].get("Active") != "yes":
        return False
    active = desktops[0]
    kind = "wayland" if os.getenv("WAYLAND_DISPLAY") else "x11"
    if active["Type"] != kind:
        return False
    reported = active.get("Desktop", "").lower()
    expected = doctor._desktop().lower()
    if expected == "plasma":
        matches = reported in ("kde", "plasma", "plasmawayland", "plasmax11", "plasma-wayland", "plasma-x11")
    else:
        matches = expected != "other" and reported == expected
    if not matches:
        return False
    if kind == "x11" and active.get("Display"):
        return active["Display"].removesuffix(".0") == os.getenv("DISPLAY", "").removesuffix(".0")
    return True



def resume(automatic=False, *, settings=None):
    """Run saved actions, or a complete reviewed snapshot for an explicit test."""
    if settings is None:
        settings = config.load()
    else:
        if not isinstance(settings, dict):
            raise ValueError("A complete settings snapshot is required for this resume test.")
        settings = settings.copy()
        if set(settings) != set(config.FIELDS) or not all(isinstance(value, str) for value in settings.values()):
            raise ValueError("A complete settings snapshot is required for this resume test.")
        config.validate(settings)
    if automatic:
        time.sleep(int(settings["RESUME_DELAY"]))
        update_environment()
        if not active_desktop() or not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
            print("No active local graphical session. Skipped resume.", flush=True)
            return 0
    failures = []
    try:
        refresh(settings)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        failures.append(f"Display: {exc}")
    if settings["OPEN_STEAM_BIG_PICTURE"] == "1":
        try:
            big_picture(settings)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            failures.append(f"Steam: {exc}")
    if failures:
        raise RuntimeError("\n".join(failures))
    return 0


def listen():
    print("Listening for system resume.", flush=True)
    subscription = ["stdbuf", "-oL", *MONITOR] if shutil.which("stdbuf") else MONITOR
    with subprocess.Popen(subscription, env=dict(os.environ, LC_ALL="C"),
                          stdout=subprocess.PIPE, text=True, errors="replace") as monitor:
        try:
            for line in monitor.stdout:
                if RESUMED.fullmatch(line.strip()):
                    try:
                        resume(automatic=True)
                    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
                        print(f"Resume action failed: {exc}", file=sys.stderr, flush=True)
        finally:
            if monitor.poll() is None:
                monitor.terminate()
    raise RuntimeError("Lost logind subscription. Check the system bus and systemd-logind.")


def unit_state(name):
    """Keep the existing user-service interface for setup and login repair."""
    return systemd.unit_state(name, user=True) or {}


def service(action):
    if action in ("enable", "status"):
        settings = config.load()
        if (settings["OPEN_STEAM_BIG_PICTURE"] == "1" and STEAM_HOOK.is_file()
                and os.access(STEAM_HOOK, os.X_OK)):
            print(f"Found {STEAM_HOOK}. If it already opens Big Picture for you, run "
                  "8bitdo-linux config OPEN_STEAM_BIG_PICTURE=0 to avoid duplicate requests.",
                  file=sys.stderr)
    if action == "enable":
        if not shutil.which("gdbus"):
            raise RuntimeError("Missing gdbus. Run 8bitdo-linux deps --minimal --apply.")
        for args in (["daemon-reload"], ["enable", UNIT], ["restart", UNIT]):
            subprocess.run(["systemctl", "--user", *args], check=True, timeout=60)
    elif action == "disable":
        subprocess.run(["systemctl", "--user", "disable", "--now", UNIT], check=True, timeout=60)
    elif action == "status":
        print(capture("systemctl", "--user", "show", UNIT, "--property=LoadState,ActiveState,UnitFileState,SubState")
              or "User service manager unavailable")
        print(f"Settings: {config.CONFIG}")
        for program in ("gdbus", "loginctl", "systemd-run", "steam", "flatpak", "kscreen-doctor", "bluetoothctl", "busctl"):
            print(f"{program}: {shutil.which(program) or 'missing'}")
    return 0
