"""Steam launchers shared by the listener and controller wizard."""
import os
from pathlib import Path
import shutil
import subprocess

from .process import capture

URI = "steam://open/bigpicture"
FLATPAK_ID = "com.valvesoftware.Steam"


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


def launch_now(_args=None):
    """A deliberate launch applies only to this request, never future resumes."""
    from . import config
    big_picture(dict(config.load(), START_STEAM="1"))
