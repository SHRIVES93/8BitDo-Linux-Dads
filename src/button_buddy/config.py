"""Read the original KEY=value format without executing shell code."""
import os
from pathlib import Path
import re
import shlex
import tempfile

from . import ROOT

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "resume-display/config"
EXAMPLE = ROOT / "config/resume-display.conf.example"
WARNING = ("HDMI mode changes can cause a loud soundbar pop even while muted. "
           "Disconnect affected audio equipment before using this option.")
MODE = r"[1-9][0-9]{1,4}x[1-9][0-9]{1,4}@[0-9]{1,3}(?:[.][0-9]{1,5})?"
FIELDS = {
    "RESUME_DELAY": r"(?:[0-9]|[1-5][0-9]|60)",
    "OPEN_STEAM_BIG_PICTURE": "[01]",
    "STEAM_CLIENT": "auto|native|flatpak",
    "START_STEAM": "[01]",
    "WAKE_DISPLAY": "[01]",
    "REFRESH_DISPLAY_DPMS": "[01]",
    "REFRESH_DISPLAY_MODE": "[01]",
    "KSCREEN_OUTPUT": r"[A-Za-z0-9_-]{1,80}",
    "KSCREEN_TEMP_MODE": MODE,
    "KSCREEN_RETURN_MODE": f"(?:{MODE})?",
}


def validate(values):
    for key, value in values.items():
        if key not in FIELDS:
            raise ValueError(f"Unknown setting {key!r}. See {EXAMPLE}")
        if not re.fullmatch(FIELDS[key], value):
            raise ValueError(f"Invalid value for {key}. See {EXAMPLE}")
    if values.get("REFRESH_DISPLAY_DPMS") == "1" and (
            values.get("WAKE_DISPLAY") == "1" or values.get("REFRESH_DISPLAY_MODE") == "1"):
        raise ValueError("For a DPMS refresh, set WAKE_DISPLAY=0 and REFRESH_DISPLAY_MODE=0.")
    return values


def _read(path):
    fields = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        tokens = shlex.split(line, comments=True)
        if not tokens:
            continue
        if len(tokens) != 1 or "=" not in tokens[0]:
            raise ValueError(f"{path}:{number} needs one KEY=value assignment.")
        key, value = tokens[0].split("=", 1)
        fields[key] = value
    return validate(fields)


def load():
    defaults = _read(EXAMPLE)
    if CONFIG.exists():
        defaults.update(_read(CONFIG))
    return validate(defaults)


def save(changes, accept_risk=False, *, track=True):
    values = load()
    validate({**values, **changes})
    if changes.get("REFRESH_DISPLAY_MODE") == "1" and values["REFRESH_DISPLAY_MODE"] != "1" and not accept_risk:
        raise ValueError(WARNING + " Confirm with --accept-hdmi-risk.")
    values.update(changes)
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    # Keep existing comments and replace the last effective assignment for each key.
    lines = (CONFIG if CONFIG.exists() else EXAMPLE).read_text(encoding="utf-8").splitlines()
    positions = {}
    for index, line in enumerate(lines):
        tokens = shlex.split(line, comments=True)
        if tokens:
            positions[tokens[0].split("=", 1)[0]] = index
    for key, value in changes.items():
        assignment = f"{key}={value}"
        if key in positions:
            lines[positions[key]] = assignment
        else:
            lines.append(assignment)
    with tempfile.NamedTemporaryFile(dir=CONFIG.parent, mode="w", encoding="utf-8", delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write("\n".join(lines) + "\n")
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp, CONFIG)
        finally:
            tmp.unlink(missing_ok=True)
    if track:
        from . import startup
        startup.remember(settings=changes)
    return values


def configure(args):
    changes = {}
    for item in args.assignments:
        key, sep, value = item.partition("=")
        if not sep:
            raise ValueError("Supply KEY=value for each setting or omit all settings to list them.")
        changes[key] = value
    values = save(changes, args.accept_hdmi_risk) if changes else load()
    print(f"# {CONFIG}")
    for key, value in values.items():
        print(f"{key}={value}")
    if values["REFRESH_DISPLAY_MODE"] == "1":
        print("# " + WARNING)
