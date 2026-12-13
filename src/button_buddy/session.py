"""Per-user Steam activation and logind event handling."""
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time

from . import config
from .display import refresh

UNIT = "resume-display.service"
STEAM_HOOK = Path("/usr/lib/systemd/system-sleep/steam-bigpicture")
URI = "steam://open/bigpicture"
FLATPAK_ID = "com.valvesoftware.Steam"
RESUMED = re.compile(r"/org/freedesktop/login1:\s+org\.freedesktop\.login1\.Manager\.PrepareForSleep\s+\(false,?\)")
MONITOR = ["gdbus", "monitor", "--system", "--dest", "org.freedesktop.login1",
           "--object-path", "/org/freedesktop/login1"]


def capture(*argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=8)
    return result.stdout.strip() if not result.returncode else ""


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


def running_steam():
    if shutil.which("flatpak"):
        try:
            if FLATPAK_ID in capture("flatpak", "ps", "--columns=application").splitlines():
                return "flatpak"
        except subprocess.TimeoutExpired:
            pass
    for path in Path("/proc").glob("[0-9]*/comm"):
        try:
            if path.stat().st_uid == os.getuid() and path.read_bytes().strip() == b"steam":
                if (path.parent / "root/.flatpak-info").exists():
                    return "flatpak"
                return "native"
        except OSError:
            continue
    return None


def steam_command(settings, uri=URI):
    active = running_steam()
    preference = settings["STEAM_CLIENT"]
    if active is None and settings["START_STEAM"] != "1":
        print("Steam is closed. Set START_STEAM=1 to allow launching it.", flush=True)
        return None
    if active and preference not in ("auto", active):
        raise RuntimeError(f"Steam is running as {active}. Check STEAM_CLIENT.")
    choice = active or preference
    if choice in ("native", "auto") and shutil.which("steam"):
        return [shutil.which("steam"), uri]
    if choice in ("flatpak", "auto") and shutil.which("flatpak"):
        if capture("flatpak", "info", "--show-ref", FLATPAK_ID):
            return [shutil.which("flatpak"), "run", FLATPAK_ID, uri]
    raise RuntimeError(f"No {choice} Steam launcher found. Check STEAM_CLIENT.")


def big_picture(settings):
    command = steam_command(settings)
    if command:
        # A separate unit keeps the client alive when the listener is stopped.
        subprocess.run(["systemd-run", "--user", "--quiet", "--collect",
                        "--property=Type=exec", "--", *command], timeout=15, check=True)
        print("Requested Steam Big Picture.", flush=True)


def active_desktop():
    """Only react in an active local graphical session owned by this user."""
    sessions = capture("loginctl", "list-sessions", "--no-legend", "--no-pager")
    for line in sessions.splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[1] != str(os.getuid()):
            continue
        props = capture("loginctl", "show-session", fields[0],
                        "--property=Active,Remote,Type")
        flags = set(props.splitlines())
        if {"Active=yes", "Remote=no"} <= flags and flags & {"Type=x11", "Type=wayland"}:
            return True
    return False


def resume(automatic=False):
    settings = config.load()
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
