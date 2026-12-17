"""Reviewed desktop preferences. Never run from login repair, resume or a controller."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from . import config, console_steam, doctor, startup
from .process import capture

FEATURES = ("steam", "cursor", "lock", "login")
_FILES = {"cursor": "kwinrc", "lock": "kscreenlockerrc"}
# Group, desired value, built-in fallback when neither user nor distro sets it.
_KEYS = {
    "cursor": {"InactivityDuration": ("Effect-hidecursor", "5", "0"),
               "hidecursorEnabled": ("Plugins", "true", "false")},
    "lock": {key: ("Daemon", "false", default) for key, default in (
        ("Autolock", "true"), ("LockOnResume", "true"), ("LockOnStart", "false"))},
}
_MANAGERS = {"plasmalogin.service": ("kcm_plasmalogin", "Plasma Login"),
             "sddm.service": ("kcm_sddm", "SDDM")}
_ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)


def _login():
    manager = capture("systemctl", "show", "display-manager.service", "--property=Id", "--value")
    if manager not in _MANAGERS:
        raise ValueError("Check your display manager’s automatic login settings. This shortcut needs Plasma Login or SDDM.")
    module, name = _MANAGERS[manager]
    settings = shutil.which("systemsettings")
    if not settings or not any(line.split()[:1] == [module] for line in capture(settings, "--list").splitlines()):
        raise ValueError(f"Couldn’t find the {name} Login Screen module in KDE System Settings.")
    return dict(state="manual", module=module, settings=settings,
                detail=f"Use {name} in KDE System Settings to turn automatic login on or off. "
                       "Finish the change in KDE.")


def _record(feature):
    return config.CONFIG.with_name(f"console-{feature}.json")


def _validate(key, value):
    if value is None:
        return
    if key == "InactivityDuration":
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,10}", value) and int(value) <= 4294967295:
            return
    elif isinstance(value, str) and value.lower() in ("true", "false", "on", "off", "yes", "no", "0", "1"):
        return
    raise ValueError("Unexpected Plasma setting. Check System Settings before making changes.")


def _original(feature):
    path = _record(feature)
    if not startup._regular(path):
        return {}
    if path.stat().st_size > 2048:
        raise ValueError("Unexpected Console setup recovery file. Review it before making changes.")
    values = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict) or not values or not values.keys() <= _KEYS[feature].keys():
        raise ValueError("Invalid Console setup recovery file. Check System Settings before making changes.")
    for key, value in values.items():
        _validate(key, value)
    return values


def _arguments(feature, key, *, local=False):
    name = _FILES[feature]
    path = config.CONFIG.parents[1] / name
    if not path.is_absolute() or path.parent.is_symlink():
        raise ValueError("Check the Plasma configuration directory before making changes.")
    startup._regular(path)
    return ["--file", str(path) if local else name, "--group", _KEYS[feature][key][0], "--key", key]


def _read(feature, key, *, local=False):
    # An absolute filename isolates the user override. A relative name also
    # sees distribution defaults and policy. Undo must preserve inheritance.
    default = "__unset__" if local else _KEYS[feature][key][2]
    value = subprocess.run(["kreadconfig6", *_arguments(feature, key, local=local), "--default", default],
                           capture_output=True, text=True, check=True, timeout=3).stdout.rstrip("\n")
    if local and value == "__unset__":
        return None
    _validate(key, value)
    return value


def _matches(key, value, desired):
    if key == "InactivityDuration":
        return int(value) == int(desired)
    return (value.lower() in ("true", "on", "yes", "1")) == (desired == "true")


def _plasma(feature):
    if not all(shutil.which(tool) for tool in ("kreadconfig6", "kwriteconfig6")):
        raise ValueError("This option needs the KDE Plasma 6 configuration tools.")
    original = _original(feature)
    if feature == "cursor" and not original:
        if not os.getenv("WAYLAND_DISPLAY") or not shutil.which("gdbus") or capture(
                "gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", "/Effects",
                "--method", "org.kde.kwin.Effects.isEffectSupported", "hidecursor") != "(true,)":
            raise ValueError("This needs the Hide Cursor effect on Plasma Wayland 6.1 or newer.")
    local = {key: _read(feature, key, local=True) for key in _KEYS[feature]}
    if original:
        changed = any(local[key] not in (value, _KEYS[feature][key][1]) for key, value in original.items())
        detail = ("Restore the previous settings. Changes made elsewhere will be kept." if changed else
                  "PudgyPad saved your previous settings. You can restore them here.")
        return dict(state="managed", detail=detail, original=original, local=local)
    effective = {key: _read(feature, key) for key in local}
    changes = {key: value for key, value in local.items()
               if not _matches(key, effective[key], _KEYS[feature][key][1])}
    if not changes:
        return dict(state="already", detail="Already configured outside PudgyPad. Nothing to change.")
    detail = ("Move the mouse to show the pointer again." if feature == "cursor" else
              "Skip automatic locking at session start, after inactivity and on wake. You can still lock manually.")
    return dict(state="available", detail=detail, original=changes, local=local, effective=effective)


def inspect(feature):
    """Return private review facts. Only state and detail belong in the UI."""
    try:
        if feature == "steam":
            return console_steam.inspect()
        if doctor._desktop() != "Plasma" or os.getenv("KDE_SESSION_VERSION", "6") != "6":
            raise ValueError("This option is available on KDE Plasma 6.")
        return _login() if feature == "login" else _plasma(feature)
    except (OSError, subprocess.SubprocessError):
        return dict(state="unavailable", detail="Couldn’t check this desktop setting. Review it in System Settings.")
    except (RuntimeError, ValueError) as exc:
        return dict(state="unavailable", detail=str(exc))


def _write(feature, key, value):
    args = ["--delete"] if value is None else [value]
    # Deleting through the cascading view can create a [$d] marker that
    # suppresses the distro default. Remove only our explicit override.
    subprocess.run(["kwriteconfig6", *_arguments(feature, key, local=value is None), *args],
                   capture_output=True, check=True, timeout=5)
    if _read(feature, key, local=True) != value:
        raise RuntimeError("Plasma did not save the requested setting.")


def _restore(feature, original):
    # Also works after an interrupted multi-key write. Never overwrite a new
    # value from System Settings or revert unrelated preferences in the file.
    skipped = False
    for key, value in original.items():
        current = _read(feature, key, local=True)
        if current == value:
            continue
        if current != _KEYS[feature][key][1]:
            skipped = True
            continue
        _write(feature, key, value)
    _record(feature).unlink()
    return skipped


def apply(feature, plan, undo):
    """Called with the settings lock held after fresh review and explicit consent."""
    if plan["state"] != ("managed" if undo else "manual" if feature == "login" else "available"):
        raise ValueError("That option is no longer available. Check Console setup again.")
    if feature == "steam":
        return console_steam.apply(plan, undo)
    if feature == "login":
        # KDE owns administrator approval, account/session selection and undo.
        subprocess.run(["systemd-run", "--user", "--quiet", "--collect", "--property=Type=exec",
                        "--", plan["settings"], plan["module"]], check=True, timeout=10)
        return "Requested KDE Login Screen. Choose your account and session there and select Apply to finish."

    original = plan["original"]
    if undo:
        skipped = _restore(feature, original)
        message = "Restored previous settings." if not skipped else "Kept newer edits. Check your settings in Plasma."
    else:
        startup._write(_record(feature), json.dumps(original) + "\n", create=True)
        attempted = {}
        try:
            for key, value in original.items():
                if _read(feature, key, local=True) != value:
                    raise ValueError("Plasma settings changed during setup.")
                attempted[key] = value
                _write(feature, key, _KEYS[feature][key][1])
            if not all(_matches(key, _read(feature, key), desired)
                       for key, (_, desired, _) in _KEYS[feature].items()):
                raise RuntimeError("The desktop policy differs from the requested settings.")
        except _ERRORS as exc:
            try:
                _restore(feature, attempted)
            except _ERRORS:
                raise RuntimeError("Some settings may have changed. Review Console setup and restore the saved "
                                   "settings or check KDE System Settings before leaving this PC unattended.") from exc
            raise RuntimeError("Couldn’t verify this change. Rolled back the requested settings.") from exc
        message = "Saved the five-second pointer timeout." if feature == "cursor" else "Saved automatic locking preferences."
    return message + " Sign out and back in to use and check the settings."
