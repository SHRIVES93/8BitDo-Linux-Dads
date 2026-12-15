"""Recover the last user-approved setup once per graphical login."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from . import ROOT, config, reconnect, session, shortcut
from .desktop import desktop_arg

ENTRY = "io.github.SHRIVES93.ButtonBuddy.Restore.desktop"
ERRORS = (OSError, RuntimeError, ValueError, subprocess.SubprocessError)
# Freeze the original schema instead of comparing old profiles to a growing
# config.FIELDS. Additive settings are optional until explicitly saved; a
# renamed/removed field or changed meaning needs an explicit schema migration.
V1_SETTINGS = frozenset({"RESUME_DELAY", "OPEN_STEAM_BIG_PICTURE", "STEAM_CLIENT", "START_STEAM",
                         "WAKE_DISPLAY", "REFRESH_DISPLAY_DPMS", "REFRESH_DISPLAY_MODE",
                         "KSCREEN_OUTPUT", "KSCREEN_TEMP_MODE", "KSCREEN_RETURN_MODE"})


def profile():
    return config.CONFIG.with_name("startup.json")


def launcher():
    return config.CONFIG.parents[1] / "autostart" / ENTRY


def entry():
    return ("[Desktop Entry]\nType=Application\nName=PudgyPad login repair\n"
            f"Exec={desktop_arg(ROOT / 'bin/8bitdo-linux')} startup restore\nTerminal=false\n")


def _regular(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Review {path}. Expected a regular file.")
    return path.exists()


def enabled():
    if not _regular(launcher()):
        return False
    if launcher().read_text() not in (entry(), entry().replace("Name=PudgyPad ", "Name=Button Buddy ’95 ")):
        raise ValueError("Another installation or a custom login entry exists. Left unchanged.")
    return True


def _lock():
    return config.transaction()


@contextmanager
def _staged(path, text):
    """Prepare a private atomic replacement before changing live state."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as out:
        temp = Path(out.name)
        try:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
            yield temp
        finally:
            temp.unlink(missing_ok=True)


def _write(path, text, *, create=False):
    with _staged(path, text) as temp:
        if create:
            os.link(temp, path)
        else:
            os.replace(temp, path)


def _validate(data):
    if (not isinstance(data, dict) or set(data) != {"version", "settings", "listener", "receiver", "key"}
            or type(data["version"]) is not int or data["version"] not in (1, 2)
            or type(data["listener"]) is not bool
            or data["key"] not in (None, *shortcut.KEYS)):
        raise ValueError("Invalid login profile. Review Customize → Recovery before saving a new profile.")
    values = data["settings"]
    if (not isinstance(values, dict) or not V1_SETTINGS.issubset(values)
            or not all(isinstance(v, str) for v in values.values())):
        raise ValueError("Incomplete login settings.")
    config.validate(values)
    pad = data["receiver"]
    if pad is not None:
        if (not isinstance(pad, list) or len(pad) != (2 if data["version"] == 1 else 3)
                or not isinstance(pad[0], str)
                or reconnect.device_id(pad[0]) != pad[0] or pad[1] not in ("connect", "xbox", "legacy")):
            raise ValueError("Invalid saved controller.")
        if data["version"] == 2:
            reconnect.device_port(pad[2])
    return data


def read_profile():
    """Read validated saved intent without creating or changing preferences."""
    if not _regular(profile()):
        raise ValueError("Missing login profile. Save the current setup again or disable login repair "
                         "in Customize → Recovery.")
    return _validate(json.loads(profile().read_text()))


def _save(data):
    _write(profile(), json.dumps(_validate(data), indent=2) + "\n")


@contextmanager
def track_change(**changes):
    """Validate and stage explicit saved intent before a serialized live change.

    A failed operation leaves the profile untouched. Preparing its replacement
    first catches invalid profiles and ordinary write failures before a service,
    shortcut or preference changes. Never adopt unrelated live-state drift.
    """
    with _lock():
        if not changes or not enabled():
            yield
            return
        data = read_profile()
        updated = {**data, **changes}
        if isinstance(changes.get("receiver"), list) and len(changes["receiver"]) == 3:
            updated["version"] = 2
        if "settings" in changes:
            updated["settings"] = {**data["settings"], **changes["settings"]}
        _validate(updated)
        if updated == data:
            yield
            return
        with _staged(profile(), json.dumps(updated, indent=2) + "\n") as temp:
            yield
            try:
                os.replace(temp, profile())
            except OSError as exc:
                raise RuntimeError("The change may already be active, but login repair could not save it. "
                                   "Save the current setup again or disable login repair in "
                                   "Customize → Recovery before signing out.") from exc


def remember(**changes):
    """Update saved intent alone; live mutations should use track_change."""
    with track_change(**changes):
        pass


def _unit(name):
    state = session.unit_state(name)
    if not state:
        raise RuntimeError("User service manager unavailable.")
    return state


def enable(units=None):
    """Take an explicit snapshot, including installations with no connected pad."""
    with _lock():
        exists = enabled()
        _regular(profile())
        _regular(config.CONFIG)
        if units is None:
            units = {name: _unit(name) for name in (session.UNIT, reconnect.UNIT)}
        listener = units[session.UNIT]
        watcher = units[reconnect.UNIT]
        try:
            key = shortcut._owned_key()
        except ValueError:
            # An unrelated or modified shortcut must never block setup.
            key = None
        receiver = reconnect.managed_receiver() if watcher.get("UnitFileState") == "enabled" else None
        data = dict(version=2 if receiver and len(receiver) == 3 else 1, settings=config.load(),
                    listener=listener.get("UnitFileState") == "enabled" and not listener.get("DropInPaths"),
                    receiver=receiver,
                    key=key)
        if not exists:
            _write(launcher(), entry(), create=True)
        try:
            _save(data)
        except BaseException:
            if not exists:
                launcher().unlink(missing_ok=True)
            raise


def disable():
    with _lock():
        if enabled():
            launcher().unlink()
        # Keep an explicit opt-out so future automatic setup respects it.
        _regular(profile())
        _write(profile(), '{"disabled": true}\n')


def _settings(values):
    present = _regular(config.CONFIG)
    current = config.load()
    # An older profile owns only the fields it saved. Preserve newer current
    # values and defaults without silently adding them to the saved intent.
    desired = config.validate({**current, **values})
    if desired["REFRESH_DISPLAY_MODE"] == "1" and current != desired:
        raise ValueError("Review the saved HDMI mode change in Customize → After resume. " + config.WARNING)
    if desired["OPEN_STEAM_BIG_PICTURE"] == "1" and session.STEAM_HOOK.is_file() and os.access(session.STEAM_HOOK, os.X_OK):
        raise ValueError("Existing Steam sleep hook detected. Review Big Picture in Customize → After resume.")
    if current == desired and present:
        return
    if present:
        with tempfile.NamedTemporaryFile(dir=config.CONFIG.parent, prefix="config.before-login-",
                                         delete=False) as copy:
            copy.write(config.CONFIG.read_bytes())
        print(f"Saved previous settings in {copy.name}")
    config.save(values, track=False)
    print("Restored Steam, delay and display settings.")


def _service(name, pad=None):
    state = _unit(name)
    path = reconnect.DIRECTORY / name
    fragment = state.get("FragmentPath")
    if (state.get("DropInPaths") or state.get("LoadState") not in ("loaded", "not-found")
            or state.get("UnitFileState", "") not in ("", "enabled", "disabled")
            or state.get("ActiveState") not in ("active", "inactive", "failed", None)):
        raise ValueError(f"Review custom, masked or transitional service {name}.")
    changed = False
    if pad:
        if not os.getenv("WAYLAND_DISPLAY") or not shutil.which("kscreen-doctor"):
            raise ValueError("Controller refresh needs Plasma Wayland and kscreen-doctor.")
        current = reconnect.managed_receiver()
        if ((fragment and fragment != str(path)) or (current and current[0] != pad[0])
                or (current and len(current) == 3 and current[2:] != pad[2:])):
            raise ValueError("Different controller watcher. Review Customize → USB & receiver.")
        if current != pad:
            _write(path, reconnect.unit_text(*pad), create=current is None)
            changed = True
    else:
        if not shutil.which("gdbus"):
            raise ValueError("Missing gdbus. Open Troubleshoot → System checks.")
        if fragment == str(path) or not fragment:
            if ROOT != Path.home() / ".local/lib/8bitdo-linux":
                raise ValueError("Missing or overridden package service. Review your installation.")
            template = (ROOT / "systemd/user/resume-display.service.in").read_text()
            expected = template.replace("@BIN@", "%h/.local/bin/8bitdo-linux")
            if _regular(path):
                if path.read_text() not in (expected, expected.replace("PudgyPad", "Button Buddy ’95"),
                                             expected.replace("PudgyPad", "8BitDo Linux")):
                    raise ValueError("Custom resume service. Left unchanged.")
            else:
                _write(path, expected, create=True)
                changed = True
        elif fragment != str(ROOT.parent.parent / "lib/systemd/user" / name) or os.path.lexists(path):
            raise ValueError("Different resume service. Left unchanged.")
    if changed or state.get("LoadState") == "not-found":
        reconnect.manager("daemon-reload")
        state = _unit(name)
        if (state.get("FragmentPath") != str(path) or state.get("DropInPaths")
                or state.get("UnitFileState") not in ("disabled", "enabled")):
            page = "After resume" if name == session.UNIT else "USB & receiver"
            raise ValueError(f"Check the restored {name} in Customize → {page}.")
    if state.get("UnitFileState") != "enabled":
        reconnect.manager("enable", name)
        print(f"Enabled {name}.")
    if changed or state.get("ActiveState") != "active":
        reconnect.manager("restart" if changed else "start", name)
        print(f"Started {name}.")
    verified = _unit(name)
    if verified.get("ActiveState") != "active" or verified.get("UnitFileState") != "enabled":
        raise RuntimeError(f"Could not verify {name}.")


def _running_listener():
    unit = _unit(session.UNIT)
    return unit.get("UnitFileState") == "enabled" and unit.get("ActiveState") == "active"


def restore():
    if os.geteuid() == 0 or not session.active_desktop():
        raise ValueError("Run login repair in your local desktop session as your normal user.")
    with _lock():
        if not enabled():
            raise ValueError("Login repair is off.")
        data = read_profile()
        failures = []
        try:
            _settings(data["settings"])
            if data["listener"]:
                if data["settings"]["REFRESH_DISPLAY_MODE"] == "1" and not _running_listener():
                    raise ValueError("Review the HDMI mode switch in Customize → After resume "
                                     "before repairing the listener.")
                _service(session.UNIT)
        except ERRORS as exc:
            failures.append(str(exc))
        if data["receiver"]:
            try:
                _service(reconnect.UNIT, data["receiver"])
            except ERRORS as exc:
                failures.append(str(exc))
        if data["key"]:
            try:
                shortcut.restore(data["key"])
            except ERRORS as exc:
                failures.append(str(exc))
        if failures:
            raise RuntimeError("\n".join(failures))
        print("Saved settings checked. No resume actions requested.")


def status():
    if not enabled():
        return "Login repair is off."
    data = read_profile()
    items = ["resume settings"]
    if data["listener"]:
        items.append("resume listener")
    if data["receiver"]:
        items.append(" ".join(data["receiver"]))
    if data["key"]:
        items.append(data["key"])
    return "Login repair is on for " + ", ".join(items) + "."


def _command(args):
    if args.action == "restore":
        return restore()
    if args.action == "enable":
        enable()
    if args.action == "disable":
        disable()
    print(status())


def register(commands):
    parser = commands.add_parser("startup", help="restore saved preferences at desktop login")
    parser.add_argument("action", choices=("status", "enable", "disable", "restore"))
    parser.set_defaults(handler=_command)
