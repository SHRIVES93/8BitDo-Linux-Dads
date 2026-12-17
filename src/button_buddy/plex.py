"""Reviewed, optional Plex HTPC setup. No changes from startup or controller events."""
import os
from pathlib import Path
import re
import shutil
import subprocess

from . import config, plex_art, plex_layout, plex_shortcut, steam

APP = "tv.plex.PlexHTPC"
FLATPAK = "/usr/bin/flatpak"
_FLATHUB = {"https://dl.flathub.org/repo", "https://flathub.org/repo"}
_INSTALL = (FLATPAK, "install", "--user", "--noninteractive", "--assumeyes")
_REF = "https://dl.flathub.org/repo/appstream/" + APP + ".flatpakref"
_ACCOUNT = re.compile(r"[1-9][0-9]{0,9}")
_ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)


def _unavailable(reason):
    return dict(state="unavailable", detail=reason)


def _query(*args):
    # Only local Flatpak metadata. Never contact an app store during review.
    return subprocess.run([FLATPAK, *args], capture_output=True, text=True,
                          check=True, timeout=4).stdout.splitlines()


def _app():
    if not shutil.which(FLATPAK):
        return _unavailable("Install Flatpak through your distribution, then recheck Plex.")
    try:
        installs = [line for line in _query("list", "--app", "--columns=application,branch,installation")
                    if line.split("\t")[:2] == [APP, "stable"]]
        if installs:
            return dict(state="already", detail="Plex HTPC is installed. Sign in inside Plex on first launch.",
                        installs=installs)
        for line in _query("remotes", "--user", "--show-disabled", "--columns=name,url,options"):
            fields = line.split("\t")
            if fields[0] != "flathub":
                continue
            if (len(fields) < 2 or fields[1].rstrip("/") not in _FLATHUB
                    or "no-gpg-verify" in line or "disabled" in line):
                return _unavailable("Check your Flathub settings or install Plex HTPC through your software center.")
            return dict(state="available", detail="Download Plex HTPC and its runtime from Flathub "
                        "for this Linux user. An internet connection is required.", remote=line)
        # Same first-time Flathub handoff as the optional Steam installer.
        return dict(state="available", remote=None,
                    detail="Download Plex HTPC and its runtime from Flathub. This may add Flathub as "
                           "a software source for this Linux user.")
    except _ERRORS:
        return _unavailable("Couldn’t check installed Flatpaks. Check Flatpak and recheck Plex.")


def _install(option):
    target = ("--app", "flathub", APP + "//stable") if option["remote"] else ("--from", _REF)
    try:
        subprocess.run(_INSTALL + target, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True, timeout=510)
    except _ERRORS:
        raise RuntimeError("Couldn’t finish the Flathub download. Check your connection and free space, "
                           "then recheck Plex before trying again.") from None
    if _app()["state"] != "already":
        raise RuntimeError("Couldn’t verify Plex HTPC. Check your installed Flatpaks and recheck Plex.")
    return "Installed Plex HTPC. Sign in inside Plex when you first open it."


def _direct(folder):
    return (folder.is_dir() and folder.resolve(strict=True) == folder
            and folder.stat().st_uid == os.geteuid())


def _native():
    """Use a known native client location, never a browser-supplied path."""
    home = Path.home()
    roots = (home / ".local/share/Steam", home / ".steam/debian-installation", home / ".steam/steam")
    installs = [root for root in roots if _direct(root) and _direct(root / "userdata")]
    # Don't edit a stale library when Steam has moved to another location.
    link = home / ".steam/root"
    if os.path.lexists(link):
        target = link.resolve(strict=True)
        installs = [root for root in installs if root == target]
    if len(installs) != 1:
        return None, {}
    root = installs[0]
    accounts = {}
    for directory in (root / "userdata").iterdir():
        if _ACCOUNT.fullmatch(directory.name) and _direct(directory / "config"):
            accounts[directory.name] = directory / "config"
    return root, accounts


def inspect(account=""):
    """Private plan. Only expose option descriptions, choices and review hashes."""
    options = {"install": _app()}
    plan = dict(accounts=[], account="", running=False, problem="", options=options)
    try:
        active = steam.running_steam()
        plan["running"] = bool(active)
        if active == "flatpak" or config.load()["STEAM_CLIENT"] == "flatpak" or not shutil.which("steam"):
            plan["problem"] = "Adding Plex to Big Picture requires native Steam. Steam Flatpak is unsupported."
            return plan
        root, accounts = _native()
        if not root or not accounts:
            plan["problem"] = "Sign in to native Steam once, exit Steam and recheck Plex."
            return plan
        plan["root"] = root
        if len(accounts) > 1:
            plan["accounts"] = sorted(accounts)
            if account not in accounts:
                return plan
            plan["account"] = account
        folder = accounts[plan["account"]] if plan["account"] else next(iter(accounts.values()))
        plan["folder"] = folder
        shortcut = plex_shortcut.inspect(folder, plex_art.icon(folder, plex_shortcut.APPID))
        if shortcut["state"] == "available" and options["install"]["state"] != "already":
            shortcut = _unavailable("Install Plex HTPC before adding a Steam shortcut.")
        options["shortcut"] = shortcut
        if shortcut.get("appid"):
            art = plex_art.inspect(folder, shortcut["appid"], include_icon=shortcut["state"] == "available")
            if shortcut["state"] == "available":
                # New shortcuts include the missing covers in the same confirmation.
                if art["state"] == "unavailable":
                    options["shortcut"] = _unavailable(art["detail"])
                else:
                    plan["new_art"] = art
            else:
                options["art"] = art
        options["layout"] = plex_layout.inspect(root)
    except _ERRORS:
        plan["problem"] = "Couldn’t verify the Steam installation. Check Steam and recheck Plex."
        plan["options"] = {"install": options["install"]}
    return plan


def apply(plan, feature, undo):
    """Use only a newly inspected plan with a matching browser review."""
    option = plan["options"].get(feature, {})
    if option.get("state") != ("managed" if undo else "available"):
        raise ValueError("This Plex option is no longer available. Recheck Plex.")
    if feature == "install":
        return _install(option)
    if plan["running"] or steam.running_steam():
        raise ValueError("Choose Steam → Exit and recheck Plex before changing the library.")
    try:
        if feature == "layout":
            plex_layout.apply(plan["root"], option, undo)
            return ("Removed the templates. Switch any active layout in Steam." if undo else
                    "Open Steam and apply the PudgyPad Plex HTPC template to the Plex shortcut.")
        folder = plan["folder"]
        shortcut = plan["options"]["shortcut"]
        appid = shortcut["appid"]
        if feature == "art":
            return plex_art.apply(folder, appid, undo, include_icon=False)
        if not undo and plex_art.inspect(folder, appid) != plan["new_art"]:
            raise ValueError("Plex artwork changed. Recheck Plex.")
        plex_shortcut.apply(folder, plex_art.icon(folder, appid), shortcut, undo)
        result = "Removed the Plex shortcut." if undo else "Added Plex HTPC to Steam."
        return result + " " + plex_art.apply(folder, appid, undo)
    except (OSError, ValueError, RuntimeError):
        raise RuntimeError("Couldn’t verify all the changes. Recheck Plex and review your Steam library "
                           "before trying again.") from None
