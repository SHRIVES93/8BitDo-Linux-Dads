"""Optional local Steam Input templates. Steam owns each shortcut's active layout."""
import stat
from pathlib import Path

from . import startup

# Steam's XInput templates use button_escape for Start and button_menu for Select.
# Leave Guide to Steam. These constants contain no user-supplied text.
_GROUPS = (
    ("button_diamond", "four_buttons", (
        ("button_a", "ENTER", "Select"), ("button_b", "ESCAPE", "Back"),
        ("button_x", "SPACE", "Play or pause"), ("button_y", "S", "Subtitles"))),
    ("dpad", "dpad", (
        ("dpad_north", "UP_ARROW", "Up"), ("dpad_south", "DOWN_ARROW", "Down"),
        ("dpad_west", "LEFT_ARROW", "Left"), ("dpad_east", "RIGHT_ARROW", "Right"))),
    ("switch", "switches", (
        ("left_bumper", "R", "Rewind"), ("right_bumper", "F", "Fast forward"),
        ("button_escape", "I", "Information"), ("button_menu", "H", "Plex home"))),
)


def _block(key, lines):
    return [f'"{key}"', '{', *('\t' + line for line in lines), '}']


def _button(name, key, action):
    press = _block("bindings", [f'"binding" "key_press {key}, {action}"'])
    extra = []
    if name == "button_menu":
        # An interruptable full press lets a hold send just Exit, without Home.
        press.extend(_block("settings", ['"interruptable" "1"']))
        hold = _block("bindings", ['"binding" "key_press E, Exit Plex"'])
        hold.extend(_block("settings", ['"long_press_time" "1000"']))
        extra = _block("Long_Press", hold)
    return _block(name, _block("activators", _block("Full_Press", press) + extra))


def _template(kind, label):
    """Write Valve's text KeyValues format with a repeated group key for each input source."""
    lines = ['"version" "3"', f'"title" "PudgyPad Plex HTPC ({label})"',
             '"description" "D-pad to browse, X to pause. Tap Select for Home or hold for one second to exit."',
             f'"controller_type" "controller_{kind}"']
    bindings = []
    for index, (source, mode, buttons) in enumerate(_GROUPS):
        bindings.append(f'"{index}" "{source} active"')
        inputs = [line for button in buttons for line in _button(*button)]
        lines.extend(_block("group", [f'"id" "{index}"', f'"mode" "{mode}"', *_block("inputs", inputs)]))
    lines.extend(_block("preset", ['"id" "0"', '"name" "Default"', *_block("group_source_bindings", bindings)]))
    lines.extend(_block("settings", []))
    return "\n".join(_block("controller_mappings", lines)) + "\n"


_TEMPLATES = {
    f"controller_{kind}_pudgypad_plex.vdf": _template(kind, label)
    for kind, label in (("xbox360", "Xbox 360"), ("xboxone", "Xbox One"))
}


def _owned(path):
    info = path.lstat()
    expected = _TEMPLATES[path.name].encode()
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == len(expected)
            and path.read_bytes() == expected)


def inspect(root: Path):
    folder = root / "controller_base/templates"
    try:
        if not folder.is_dir() or folder.resolve(strict=True) != folder:
            return dict(state="unavailable", detail="Open Steam once and check its controller templates folder. "
                        "PudgyPad needs a direct path.")
        identity = folder.stat()
        owned = []
        conflict = False
        for name in _TEMPLATES:
            try:
                if _owned(folder / name):
                    owned.append(name)
                else:
                    conflict = True
            except FileNotFoundError:
                continue
    except (OSError, RuntimeError):
        return dict(state="unavailable", detail="Couldn’t read Steam’s controller templates folder.")
    if owned:
        detail = ("Choose PudgyPad Plex HTPC in the shortcut’s Steam Input templates." if len(owned) == len(_TEMPLATES)
                  else "Only one original template remains. Remove it here. Edited files will stay in place.")
        state = "managed"
    elif conflict:
        return dict(state="unavailable", detail="A custom Plex template uses the same filename. Keep it or rename it.")
    else:
        state = "available"
        detail = "Add local Plex HTPC templates for Xbox 360 and Xbox One layouts. Choose one in Steam to use it."
    return dict(state=state, detail=detail, directory=[identity.st_dev, identity.st_ino], owned=owned)


def apply(root: Path, plan, undo):
    if plan["state"] != ("managed" if undo else "available") or inspect(root) != plan:
        raise ValueError("Steam Input templates changed. Review Plex HTPC again.")
    folder = root / "controller_base/templates"
    if undo:
        for name in plan["owned"]:
            path = folder / name
            if not _owned(path):
                raise ValueError("A template changed. Review Plex HTPC again.")
            path.unlink()
        return

    added = []
    try:
        for name, template in _TEMPLATES.items():
            path = folder / name
            startup._write(path, template, create=True)
            added.append(path)
            if not _owned(path):
                raise RuntimeError("Couldn’t verify a Steam Input template. Review Plex HTPC again.")
    except (OSError, RuntimeError):
        for path in added:
            if _owned(path):
                path.unlink()
        raise
