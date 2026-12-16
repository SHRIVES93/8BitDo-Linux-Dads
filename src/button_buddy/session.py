"""Per-user logind listener and resume action ordering."""
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import threading

from . import ROOT, config, systemd
from .display import refresh
from .process import capture
from .steam import FLATPAK_ID, big_picture

UNIT = "resume-display.service"
STEAM_HOOK = Path("/usr/lib/systemd/system-sleep/steam-bigpicture")
RESUMED = re.compile(r"/org/freedesktop/login1:\s+org\.freedesktop\.login1\.Manager\.PrepareForSleep\s+\(false,?\)")
SUSPENDING = re.compile(RESUMED.pattern.replace("false", "true"))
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


def desktop_problem(*, require_active=True):
    """Explain why the user's shared environment cannot safely target a desktop."""
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        return ("No desktop display is available. If you’re using SSH, return to the PC. "
                "Open PudgyPad on the TV or monitor you’ll play on for setup and testing.")
    from . import doctor

    desktops = []
    for line in capture("loginctl", "list-sessions", "--no-legend", "--no-pager").splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[1] != str(os.getuid()):
            continue
        # loginctl requires one property name per option; a comma-separated
        # list (accepted by systemctl) silently selects no session properties.
        raw = capture("loginctl", "show-session", fields[0],
                      "--property=Active", "--property=Remote", "--property=Type",
                      "--property=Desktop", "--property=Display", "--property=State")
        properties = dict(item.split("=", 1) for item in raw.splitlines() if "=" in item)
        if properties.get("Remote") == "no" and properties.get("Type") in ("x11", "wayland"):
            desktops.append(properties)
    if not desktops:
        return "No local graphical session was found for this user. Sign in to your desktop and reopen PudgyPad."
    if len(desktops) != 1:
        return "More than one local desktop session is open for this user. Close the extra sessions and reopen PudgyPad."
    active = desktops[0]
    if active.get("Active") == "no":
        if require_active:
            return ("This desktop is not in the foreground on the PC. Remote Desktop (RDP) can leave the "
                    "sign-in screen in control of the gamepad. You can view status and edit labels here. "
                    "For setup and tests, use the active desktop on your TV or monitor.")
        # KRDP can leave a logged-in desktop behind the physical greeter while
        # sharing its virtual display. Opening the UI must not switch that seat.
        if active.get("State") != "online":
            return "The inactive desktop could not be confirmed as logged in. Open PudgyPad from a running desktop."
    elif active.get("Active") != "yes":
        return "The login manager could not confirm an active desktop session. Reopen PudgyPad from your local desktop."
    kind = "wayland" if os.getenv("WAYLAND_DISPLAY") else "x11"
    if active["Type"] != kind:
        return "PudgyPad's display type does not match the active desktop. Reopen it from that desktop."
    reported = active.get("Desktop", "").lower()
    expected = doctor._desktop().lower()
    if expected == "plasma":
        matches = reported in ("kde", "plasma", "plasmawayland", "plasmax11", "plasma-wayland", "plasma-x11")
    else:
        matches = expected != "other" and reported == expected
    if not matches:
        return ("PudgyPad's desktop environment could not be matched to the active login. "
                "Reopen it from your desktop; sign out and back in if the desktop environment has changed.")
    if (kind == "x11" and active.get("Display")
            and active["Display"].removesuffix(".0") != os.getenv("DISPLAY", "").removesuffix(".0")):
        return "PudgyPad points to a different X11 display. Reopen it from the active desktop."
    return None


def active_desktop():
    """Fail closed when the user's shared environment may target another login."""
    return desktop_problem() is None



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


def controller_refresh(*, manual=False):
    # DPMS restoration defers termination signals on its process's main
    # thread. A background reader cannot block them for the listener.
    action = ["cec", "shortcut"] if manual else ["display", "refresh", "--apply"]
    subprocess.run([str(ROOT / "bin/8bitdo-linux"), *action],
                   check=True, timeout=30, stdin=subprocess.DEVNULL)


def _after_sleep(before, canceled=None):
    from . import controller_wake, doctor
    enabled = controller_wake.selected()
    if not enabled and not (before and before.profiles):
        return resume(automatic=True)
    settings = config.load()
    if not enabled or not controller_wake.match(before, int(settings["RESUME_DELAY"]), canceled):
        print("No new selected gamepad after sleep. Skipped controller launch.", flush=True)
        return
    update_environment()
    if (canceled and canceled.is_set()) or not active_desktop():
        print("No active local desktop. Skipped controller launch.", flush=True)
        return
    # This option is its own routine. Never combine it with a saved HDMI
    # mode cycle or send a second Steam request alongside a system sleep hook.
    print("Selected controller reconnected after sleep.", flush=True)
    if doctor._desktop() == "Plasma" and os.getenv("WAYLAND_DISPLAY") and shutil.which("kscreen-doctor"):
        try:
            controller_refresh()
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"Controller display refresh failed: {exc}", file=sys.stderr, flush=True)
    if canceled and canceled.is_set():
        return
    if STEAM_HOOK.is_file() and os.access(STEAM_HOOK, os.X_OK):
        print("Leaving Steam to the existing system sleep hook.", flush=True)
    else:
        big_picture(settings)


def _controller_resume(before, canceled):
    try:
        _after_sleep(before, canceled)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Controller resume failed: {exc}", file=sys.stderr, flush=True)


def listen():
    from . import controller_wake, pad_shortcuts
    print("Listening for system resume.", flush=True)
    subscription = ["stdbuf", "-oL", *MONITOR] if shutil.which("stdbuf") else MONITOR
    with subprocess.Popen(subscription, env=dict(os.environ, LC_ALL="C"),
                          stdout=subprocess.PIPE, text=True, errors="replace") as monitor:
        before = None
        canceled = threading.Event()
        stop = pad_shortcuts.start()
        try:
            for line in monitor.stdout:
                try:
                    if SUSPENDING.fullmatch(line.strip()):
                        canceled.set()
                        pad_shortcuts.reset()
                        before = None
                        before = controller_wake.prepare()
                    elif RESUMED.fullmatch(line.strip()):
                        pad_shortcuts.reset()
                        snapshot, before = before, None
                        if snapshot and snapshot.profiles:
                            # Keep reading logind while waiting for late input. A second
                            # suspend invalidates the pending action immediately.
                            canceled.set()
                            canceled = threading.Event()
                            threading.Thread(target=_controller_resume, args=(snapshot, canceled),
                                             name="controller-resume", daemon=True).start()
                        else:
                            _after_sleep(snapshot)
                except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
                    print(f"Resume action failed: {exc}", file=sys.stderr, flush=True)
        finally:
            canceled.set()
            stop.set()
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
