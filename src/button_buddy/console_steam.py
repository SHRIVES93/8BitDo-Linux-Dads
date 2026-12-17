"""Opt-in Steam launch at desktop sign-in, independent of resume and login repair."""
import os
from pathlib import Path
import subprocess

from . import browser_launch, config, startup, steam
from .desktop import desktop_arg

ENTRY = "io.github.SHRIVES93.PudgyPad.BigPicture.desktop"


def _entry(command):
    return ("[Desktop Entry]\nType=Application\nName=PudgyPad Steam Big Picture\n"
            f"Exec={desktop_arg(command[0])} {' '.join(command[1:])}\nTerminal=false\n")


# The browser service resolves executables on this fixed PATH. Recognize those
# exact launchers even after Steam is removed or the preferred client changes.
_ENTRIES = {
    _entry([str(Path(root) / binary), *args, steam.URI]): label
    for root in browser_launch.SYSTEM_PATH.split(os.pathsep)
    for binary, args, label in (("steam", [], "native Steam"),
                                ("flatpak", ["run", steam.FLATPAK_ID], "Steam Flatpak"))
}


def _launcher():
    return config.CONFIG.parents[1] / "autostart" / ENTRY


def _conflict(directory):
    """Look for common Steam launchers without following other apps' links."""
    roots = os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg"
    folders = [directory, *(Path(p) / "autostart" for p in roots.split(os.pathsep) if p.startswith("/"))]
    seen = set()
    for folder in folders:
        for path in folder.glob("*.desktop"):
            if path.name in seen:
                continue
            seen.add(path.name)  # A hidden user entry can mask a system launcher.
            if path.name == ENTRY:
                return True
            named = "steam" in path.name.lower()
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
                if named:
                    return True
                continue
            lines = path.read_bytes().lower().splitlines()
            if b"hidden=true" in lines:
                continue
            if named or any(line.startswith(b"exec=") and b"steam" in line for line in lines):
                return True
    return False


def inspect():
    path = _launcher()
    if not path.is_absolute() or path.parent.is_symlink() or path.parent.parent.is_symlink():
        return dict(state="unavailable", detail="Check your desktop’s Autostart folder. PudgyPad needs a direct path.")
    if os.path.lexists(path):
        if not path.is_symlink() and path.is_file() and path.stat().st_size < 8192:
            entry = path.read_bytes().decode("utf-8", errors="replace")
            if entry in _ENTRIES:
                return dict(state="managed", entry=entry,
                            detail=f"PudgyPad has a sign-in launcher for {_ENTRIES[entry]}.")
        return dict(state="unavailable", detail="A custom or edited Big Picture launcher exists. Review it in Autostart.")
    if _conflict(path.parent):
        return dict(state="unavailable", detail="Another Steam startup entry may already run. Check Autostart "
                    "and Steam → Settings → Interface to avoid launching twice.")
    try:
        entry = _entry(steam.steam_command(dict(config.load(), START_STEAM="1")))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        entry = None
    if entry not in _ENTRIES:
        return dict(state="unavailable", detail="Check your Steam installation and selected client in Settings.")
    return dict(state="available", entry=entry,
                detail=f"Start {_ENTRIES[entry]} in Big Picture each time you sign in to the desktop.")


def apply(plan, undo):
    path = _launcher()
    if plan["state"] != ("managed" if undo else "available") or inspect() != plan:
        raise ValueError("Steam startup changed. Check Console setup again.")
    if undo:
        path.unlink()
        if os.path.lexists(path):
            raise RuntimeError("Check Autostart. The Big Picture launcher is still present.")
        return "Removed PudgyPad’s Big Picture sign-in launcher."
    startup._write(path, plan["entry"], create=True)
    if path.is_symlink() or path.read_bytes() != plan["entry"].encode():
        raise RuntimeError("Couldn’t verify the Big Picture launcher. Check Autostart.")
    return "Big Picture startup saved. Sign out and back in to test it."
