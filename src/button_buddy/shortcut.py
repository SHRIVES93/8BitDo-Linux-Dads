"""Manage one Plasma command shortcut via the per-user KGlobalAccel service."""
import json
import os
from pathlib import Path
import shutil
import string
import subprocess
import tempfile

from . import APP_NAME, ROOT, config, steam
from .desktop import desktop_arg

DEFAULT_KEY = "Ctrl+Alt+Shift+R"
COMMUNITY_LAYOUT_URI = "steam://controllerconfig/443510/3857532588"
KEYS = tuple("Ctrl+Alt+Shift+" + c for c in string.ascii_uppercase)
COMPONENT = "io.github.SHRIVES93.RefreshTV.desktop"
NAME = f"{APP_NAME} – Refresh TV"
PREVIOUS_NAME = "8BitDo Linux – Refresh TV"
MANUAL_COMMAND = "cec shortcut"
PREVIOUS_COMMAND = "display refresh --apply"
TOOL = ROOT / "bin/8bitdo-linux"
ACTION = (4, COMPONENT, "_launch", NAME, NAME)


def _code(key):
    if key not in KEYS:
        raise ValueError("Choose Ctrl+Alt+Shift and one uppercase letter A–Z.")
    # Qt::ControlModifier | Qt::AltModifier | Qt::ShiftModifier
    return 0x0E000000 | ord(key[-1])


def _call(method, signature, *args, reply=None):
    cmd = ["busctl", "--user", "--no-pager", "--auto-start=no", "--timeout=4s",
           "--json=short", "call", "org.kde.kglobalaccel", "/kglobalaccel",
           "org.kde.KGlobalAccel", method, signature, *map(str, args)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                              stdin=subprocess.DEVNULL, timeout=6)
    except FileNotFoundError as exc:
        raise RuntimeError("Missing busctl. Run 8bitdo-linux deps --features display --apply.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Plasma timed out during {method}. Check your session.") from exc
    if proc.returncode:
        raise RuntimeError(f"Plasma shortcut service failed during {method}. "
                           f"Use your Plasma desktop terminal. {proc.stderr.strip()[-200:]}")
    if reply is None:
        return
    try:
        message = json.loads(proc.stdout)
        if message["type"] != reply or len(message["data"]) != 1:
            raise ValueError
        value = message["data"][0]
        if not isinstance(value, bool if reply == "b" else list):
            raise ValueError
        return value
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected Plasma response to {method}. Check busctl JSON support.") from exc


def _available(key):
    return _call("globalShortcutAvailable", "(ai)s", 4, _code(key), 0, 0, 0, "", reply="b")


def _bindings():
    result = []
    for item in _call("shortcutKeys", "as", *ACTION, reply="a(ai)"):
        if (not isinstance(item, list) or len(item) != 1 or not isinstance(item[0], list)
                or not 1 <= len(item[0]) <= 4 or any(type(i) is not int for i in item[0])):
            raise RuntimeError("Plasma returned an unreadable shortcut. Check System Settings.")
        seq = list(item[0])
        while seq and seq[-1] == 0:
            seq.pop()
        if seq:
            result.append(seq)
    return result


def _matches(key):
    code = _code(key)
    if _bindings() != [[code]]:
        return False
    owner = _call("actionList", "(ai)", 4, code, 0, 0, 0, reply="as")
    return owner[:2] == [COMPONENT, "_launch"]


def _path():
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    if not data.is_absolute():
        raise ValueError("XDG_DATA_HOME must be an absolute path.")
    return data / "kglobalaccel" / COMPONENT


def _entry(key, name=NAME, command=MANUAL_COMMAND):
    return (
        "[Desktop Entry]\nType=Application\n"
        f"Name={name}\nExec={desktop_arg(TOOL)} {command}\n"
        "Icon=8bitdo-linux\nStartupNotify=false\nX-KDE-GlobalAccel-CommandShortcut=true\n"
        f"X-8BitDo-Linux-Shortcut={key}\n"
    ).encode()


def _owned_launcher():
    """Only manage an unmodified desktop file from this installation."""
    target = _path()
    roots = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    for base in [target.parent.parent, *[Path(d) for d in roots.split(":") if d.startswith("/")]]:
        for folder in ("applications", "kglobalaccel"):
            candidate = base / folder / COMPONENT
            if candidate != target and candidate.exists():
                raise ValueError(f"Another launcher uses this shortcut ID at {candidate}. Left unchanged.")
    if not os.path.lexists(target):
        return None
    if not target.is_symlink() and target.is_file() and target.stat().st_size < 8192:
        contents = target.read_bytes()
        for key in KEYS:
            for name in (NAME, "Button Buddy ’95 – Refresh TV", PREVIOUS_NAME):
                for command in (MANUAL_COMMAND, PREVIOUS_COMMAND):
                    if contents == _entry(key, name, command):
                        return key, name, command
    raise ValueError(f"Unrecognized or edited shortcut at {target}. Left unchanged.")


def _owned_key():
    launcher = _owned_launcher()
    return launcher[0] if launcher else None


def upgrade_manual():
    """Switch an existing, verified Plasma launcher during explicit CEC setup."""
    original = _owned_launcher()
    if not original:
        return False
    key, name, command = original
    with config.transaction():
        if not os.getenv("WAYLAND_DISPLAY") or not _matches(key):
            raise ValueError("Check the Refresh TV assignment in Plasma Wayland. Launcher left unchanged.")
        if command == MANUAL_COMMAND:
            return False
        target = _path()
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
            try:
                tmp.write(_entry(key, name))
                tmp.flush()
                os.fchmod(tmp.fileno(), 0o700)
                if _owned_launcher() != original:
                    raise ValueError("The launcher changed during setup. File left untouched.")
                os.replace(tmp.name, target)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
        return True


def _report(state, key, message):
    legacy = Path.home() / ".local/bin/refresh-tv.sh"
    return {"state": state, "key": key, "message": message,
            "legacy": legacy.is_file() and os.access(legacy, os.X_OK)}


def inspect(key=DEFAULT_KEY):
    """Query the live session without executing or changing a shortcut."""
    _code(key)
    try:
        current = _owned_key()
    except ValueError as exc:
        return _report("changed", key, str(exc))
    if not os.environ.get("WAYLAND_DISPLAY"):
        return _report("blocked", key, f"Open {APP_NAME} in your Plasma Wayland desktop session.")
    try:
        if current:
            if _matches(current):
                return _report("installed", current, f"Plasma has registered {current} for Refresh TV.")
            return _report("changed", current, "The saved shortcut and Plasma differ. "
                           "Check Refresh TV in System Settings → Shortcuts.")
        if not shutil.which("kscreen-doctor"):
            return _report("blocked", key, "Missing kscreen-doctor. Run 8bitdo-linux deps --features display --apply.")
        if not os.access(TOOL, os.X_OK):
            return _report("blocked", key, f"Missing executable at {TOOL}. Reinstall {APP_NAME}.")
        if _bindings():
            return _report("changed", key, "Plasma has a previous Refresh TV assignment. "
                           "Check System Settings → Shortcuts before installing.")
        if not _available(key):
            return _report("conflict", key, f"Plasma already uses {key}. Keep your binding or choose another letter.")
    except RuntimeError as exc:
        return _report("blocked", key, str(exc))
    return _report("available", key, f"{key} is available. By default it refreshes all screens for two seconds. "
                   "With HDMI-CEC enabled it requests the PC input instead.")


def install(key=DEFAULT_KEY):
    from . import startup
    with startup.track_change(key=key):
        return _install(key)


def _install(key):
    state = inspect(key)
    if state["state"] == "installed":
        if state["key"] != key:
            raise ValueError(f"{state['message']} Remove that shortcut before changing its key.")
        return state
    if state["state"] != "available":
        raise ValueError(state["message"])

    _publish(key)
    return _register(key, created=True)


def _publish(key):
    target = _path()
    target.parent.mkdir(parents=True, exist_ok=True)
    # Publish only a complete launcher. A concurrently created file wins.
    with tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
        tmp.write(_entry(key))
        tmp.flush()
        # KIO adds a header on first use of a non-executable launcher outside
        # applications/. Make this private launcher executable from the start.
        os.fchmod(tmp.fileno(), 0o700)
        os.link(tmp.name, target)


def restore(key):
    """Recover a missing binding or launcher without displacing another shortcut."""
    if not os.getenv("WAYLAND_DISPLAY") or not shutil.which("kscreen-doctor"):
        raise ValueError("Check Plasma Wayland and kscreen-doctor before restoring the shortcut.")
    current = _owned_key()
    if current and current != key:
        raise ValueError("Refresh TV uses a different shortcut. Left unchanged.")
    if _matches(key):
        if not current:
            _publish(key)
        return
    if _bindings() or not _available(key):
        raise ValueError("Plasma shortcut conflict. Review Refresh TV under Customize.")
    if not current:
        return _install(key)
    return _register(key, created=False)


def _register(key, *, created):
    try:
        # Follow Plasma's Shortcuts KCM. Registering a temporary action makes
        # KGlobalAccel load the desktop file and create its _launch action.
        _call("doRegister", "as", 4, COMPONENT, "", NAME, "")
        _call("unregister", "ss", COMPONENT, "", reply="b")
        if _bindings() or not _available(key):
            raise RuntimeError("A shortcut appeared during setup. Check Plasma's shortcut settings.")
        _call("setForeignShortcutKeys", "asa(ai)", *ACTION, 1, 4, _code(key), 0, 0, 0)
        if not _matches(key):
            raise RuntimeError("Plasma did not confirm this shortcut. Try another key.")
    except (RuntimeError, OSError, KeyboardInterrupt) as error:
        # Undo only our new launcher and assignment, even after a lost reply.
        if created and _owned_key() == key:
            _path().unlink()
            try:
                if _bindings() == [[_code(key)]]:
                    _call("unregister", "ss", COMPONENT, "_launch", reply="b")
            except (RuntimeError, OSError) as cleanup:
                raise RuntimeError(f"{error} Check Refresh TV in Plasma after reconnecting. {cleanup}") from error
        raise
    return _report("installed", key, f"Plasma registered {key} for Refresh TV.")


def remove():
    from . import startup
    with startup.track_change(key=None):
        return _remove()


def _remove():
    key = _owned_key()
    if not key:
        return _report("available", DEFAULT_KEY, f"No shortcut installed by this copy of {APP_NAME}.")
    if not _matches(key):
        raise ValueError("The Plasma assignment changed. Review Refresh TV in System Settings → Shortcuts.")
    if not _call("unregister", "ss", COMPONENT, "_launch", reply="b") or _bindings():
        raise RuntimeError("Plasma did not confirm removal. The launcher was kept.")
    if _owned_key() != key:
        raise ValueError("The launcher changed during removal. File left untouched.")
    _path().unlink()
    return _report("available", key, f"Removed {key} from Plasma. Steam bindings are unchanged.")


def open_steam(*, community_layout=False):
    """User-initiated navigation only. Steam owns its controller layouts."""
    settings = {**config.load(), "START_STEAM": "1"}
    launcher = steam.steam_command(settings, COMMUNITY_LAYOUT_URI if community_layout else "steam://open/settings")
    subprocess.run(["systemd-run", "--user", "--quiet", "--collect",
                    "--property=Type=exec", "--", *launcher], timeout=15, check=True)
    if community_layout:
        return "Requested the PudgyPad community layout in Steam."
    return "Requested Steam settings. Open Controller and find Guide Button Chord Layout."


def prepare(key=DEFAULT_KEY, *, community_layout=False):
    """Prepare the desktop binding, then hand off the remaining assignment to Steam."""
    if community_layout and key != DEFAULT_KEY:
        raise ValueError(f"The PudgyPad community layout requires {DEFAULT_KEY}.")
    result = install(key)
    ready = f"Desktop shortcut {result['key']} is ready."
    if community_layout:
        mapping = ("Review the full Guide Button Chord Layout in Steam. Choose Apply Layout, "
                   "then hold Xbox/Guide/Home and tap X to test it.")
    else:
        mapping = (f"Assign Xbox/Guide/Home + X to {result['key']} and save the layout. "
                   "The controller mapping still needs to be tested.")
    try:
        requested = open_steam(community_layout=community_layout)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        # A Steam launch failure does not undo a successfully registered key.
        # A deliberate retry reuses that key through install's ownership checks.
        return {**result, "steam_requested": False,
                "message": f"{ready} The Steam request could not be confirmed. {str(exc)[:500]}. "
                           "Try again or map the shortcut manually in Steam’s Guide Button Chord Layout."}
    return {**result, "steam_requested": True,
            "message": f"{ready} {requested} {mapping}"}


def _command(args):
    if args.action == "remove":
        if args.apply:
            print(remove()["message"])
        else:
            key = _owned_key()
            print(f"Preview only. Pass --apply to remove {key} from Plasma." if key
                  else f"No shortcut installed by this copy of {APP_NAME}.")
        return 0
    if args.action == "install" and args.apply:
        result = install(args.key)
    else:
        result = inspect(args.key)
    print(result["message"])
    if result["legacy"]:
        print("Found ~/.local/bin/refresh-tv.sh. Keep its current shortcut if it already works.")
    if args.action == "install" and result["state"] == "available":
        print("Preview only. Pass --apply to create the Plasma shortcut.")
    if result["state"] == "installed":
        print(f"Steam Input → Guide Button Chord Layout → X → {result['key']}")
        if args.action == "install" and args.key != result["key"]:
            print("Remove the previous shortcut first to change its key.")
            return 1
    return 0 if result["state"] in ("available", "installed") else 1


def register(subparsers):
    parser = subparsers.add_parser("shortcut", help="manage the Plasma TV refresh shortcut")
    parser.set_defaults(handler=_command)
    actions = parser.add_subparsers(dest="action", required=True)
    for name, label in (("status", "check the binding and key availability"),
                        ("install", "preview or register the TV shortcut"),
                        ("remove", "preview or remove only this app's shortcut")):
        action = actions.add_parser(name, help=label)
        if name != "remove":
            action.add_argument("--key", default=DEFAULT_KEY,
                                help="Ctrl+Alt+Shift and one uppercase letter, default %(default)s")
        if name != "status":
            action.add_argument("--apply", action="store_true", help="make changes to Plasma")
