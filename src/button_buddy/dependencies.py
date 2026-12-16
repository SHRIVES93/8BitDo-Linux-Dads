"""One dependency plan for the desktop wizard, CLI and pre-Python installer."""
import os
import shlex
import subprocess

from . import ROOT, decky

HELPER = ROOT / "bin/dependencies"


def features():
    groups = ("gui", "bluetooth", "usb")
    desktops = os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")
    if {"KDE", "Plasma"}.intersection(desktops) or os.environ.get("KDE_FULL_SESSION") == "true":
        groups += ("display",)
    return groups


def check(selected):
    """The first line contains flags and fixed package IDs, the rest is for people."""
    groups = ",".join(selected)
    proc = subprocess.run([str(HELPER), "--report", "--features", groups],
                          capture_output=True, text=True, errors="replace", timeout=30,
                          stdin=subprocess.DEVNULL)
    header, sep, summary = proc.stdout.partition("\n")
    fields = header.split("\t")
    if (proc.returncode not in (0, 1) or not sep or len(fields) != 3
            or fields[0] != str(1 - proc.returncode) or fields[1] not in ("0", "1")):
        raise RuntimeError(proc.stderr.strip() or "Could not read the dependency report.")
    cmd = shlex.join([str(ROOT / "bin/8bitdo-linux"), "deps", "--features", groups, "--apply"])
    return {"ready": fields[0] == "1", "can_install": fields[1] == "1",
            "packages": tuple(fields[2].split()), "summary": summary.strip(), "command": cmd}


def install(selected, packages):
    if not packages:
        raise ValueError("Check for missing packages before installation.")
    # The helper independently derives its package list, and refuses a stale plan.
    # Let the manager finish even if downloads take longer than a GUI command.
    proc = subprocess.run([str(HELPER), "--features", ",".join(selected),
                           "--apply", "--yes", "--approved", " ".join(packages)],
                          capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
    if proc.returncode:
        detail = (proc.stderr.strip() or proc.stdout.strip())[-900:]
        raise RuntimeError(detail or "Installation was cancelled or could not finish. "
                           "Choose Check again to review the package plan before retrying.")
    return check(selected)


def _handle(args):
    if args.apply and os.geteuid() == 0:
        raise RuntimeError("Run deps --apply as your regular user. Only the package manager needs authorization.")
    cmd = [str(HELPER), "--features", args.features]
    if args.with_steam:
        cmd.append("--with-steam")
    if args.apply:
        cmd.append("--apply")
    if args.yes:
        cmd.append("--yes")
    # Inherit the terminal for sudo and the native package-manager prompt.
    result = subprocess.run(cmd).returncode
    if args.with_decky:
        print("\n" + decky.describe(decky.report()))
    return result


def register(commands):
    parser = commands.add_parser("deps", help="check or install missing system tools")
    parser.set_defaults(handler=_handle)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--features", default="auto", help="comma-separated core,gui,native-gui,bluetooth,usb,display,pro3")
    selection.add_argument("--minimal", dest="features", action="store_const", const="core", help="core only")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--check", action="store_true", help="preview packages without installing (default)")
    choice.add_argument("--apply", action="store_true", help="install missing packages and check again")
    parser.add_argument("--yes", action="store_true", help="accept the package transaction with --apply")
    parser.add_argument("--with-steam", action="store_true",
                        help="if absent, install Steam for this account from Flathub (may add a user remote)")
    parser.add_argument("--with-decky", action="store_true",
                        help="also check optional Decky Loader and plugin files; never installs them or changes readiness")
