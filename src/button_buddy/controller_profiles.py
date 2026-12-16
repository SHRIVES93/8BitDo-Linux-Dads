"""Private controller labels and optional actions for exact connections.

A binding identifies a detected connection, not a physical controller behind a
receiver. Steam player numbers are dated observations explicitly confirmed by
the user; this module does not discover devices or change Steam's order.
"""
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from uuid import UUID, uuid4

from . import config, controller_catalog

COLORS = {
    "mint": "#4dd6b6",
    "blue": "#6ba8ff",
    "violet": "#b49aff",
    "coral": "#ff9588",
    "amber": "#f4c66a",
    "pink": "#ed9ace",
}
VERSION = 1
MAX_BYTES = 262144
MAX_PROFILES = 100
EDITABLE = frozenset({"model_id", "colorway", "nickname", "color", "preferred_player", "binding"})
OPTIONS = frozenset({"connection_type", "wake_launch", "shortcuts"})
EDITABLE |= OPTIONS
FIELDS = EDITABLE | {"id", "steam_player", "steam_confirmed_at"}
PATHS = ("auto", "receiver", "adapter", "adapter2", "bluetooth", "wired")
DISABLED = {"steam": "off", "refresh": "off", "sleep": "off"}
_PORT = re.compile(r"[0-9]+-[0-9]+(?:\.[0-9]+)*")
_USB_ID = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}")
_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}")
_ADAPTER = re.compile(r"hci[0-9]+")
_MODEL = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class ProfileError(ValueError):
    """Labels need review; leave the existing file unchanged."""


def path():
    return config.CONFIG.with_name("controller-profiles.json")


def _text_matches(pattern, value, maximum=100):
    return isinstance(value, str) and len(value) <= maximum and pattern.fullmatch(value)


def _player(value):
    if value is not None and (type(value) is not int or not 1 <= value <= 4):
        raise ProfileError("Choose Player 1 through Player 4, or leave the player unassigned.")
    return value


def _binding(value):
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ProfileError("Choose a detected connection before linking this controller label.")
    if value.get("kind") == "usb" and set(value) == {"kind", "port", "id"}:
        if _text_matches(_PORT, value["port"]) and _text_matches(_USB_ID, value["id"]):
            return dict(value)
    if value.get("kind") == "bluetooth" and set(value) == {"kind", "address", "adapter"}:
        if _text_matches(_ADDRESS, value["address"]) and _text_matches(_ADAPTER, value["adapter"], 32):
            return dict(value)
    raise ProfileError("The saved connection needs an exact USB port and ID, or Bluetooth address and adapter.")


def binding_for(device):
    """Return an exact, non-inferred connection from discovery or a setup target.

    Quick setup stores Bluetooth addresses in its row key. Never fall back to
    its shared USB adapter if the controller's own address is unavailable.
    """
    if not isinstance(device, dict):
        return None
    if isinstance(device.get("device"), dict):
        device = device["device"]
    if "address" in device or device.get("kind") == "bluetooth-controller":
        address = device.get("address")
        adapter = device.get("adapter")
        key = device.get("key")
        if address is None and isinstance(key, str):
            match = re.fullmatch(r"bluetooth:(hci[0-9]+):((?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2})", key)
            if match and match[1] == adapter:
                address = match[2]
        value = {"kind": "bluetooth", "address": address.upper() if isinstance(address, str) else address,
                 "adapter": adapter}
    else:
        identity = device.get("id")
        value = {"kind": "usb", "port": device.get("port"),
                 "id": identity.lower() if isinstance(identity, str) else identity}
    try:
        return _binding(value)
    except ProfileError:
        return None


def find_by_binding(profiles, binding):
    """Find an exact connection only; duplicate models and USB IDs are normal."""
    if binding is None:
        return None
    binding = _binding(binding)
    found = next((profile for profile in profiles if profile.get("binding") == binding), None)
    return deepcopy(found)


def _normalize_model(fields):
    """The original Rare model ID is the only label that identifies a finish."""
    if fields.get("model_id") != controller_catalog.LEGACY_RARE:
        return fields
    if fields.get("colorway") not in (None, controller_catalog.RARE_FINISH):
        raise ProfileError("The Rare 40th Anniversary Edition has a conflicting finish.")
    return dict(fields, model_id=controller_catalog.ULTIMATE_3, colorway=controller_catalog.RARE_FINISH)


def automation_enabled(fields):
    keys = fields.get("shortcuts", DISABLED)
    return fields.get("wake_launch") is True or keys != DISABLED


def _options(profile):
    via = profile.get("connection_type", "auto")
    binding = profile["binding"]
    if via not in PATHS or (binding and via != "auto" and
                            (via == "bluetooth") != (binding["kind"] == "bluetooth")):
        raise ProfileError("Choose a matching USB connection or direct Bluetooth.")
    if type(profile.get("wake_launch", False)) is not bool:
        raise ProfileError("Choose whether to launch on controller wake.")
    keys = profile.get("shortcuts", DISABLED)
    choices = ("off", "start-select", "select-a", "select-b")
    if (not isinstance(keys, dict) or keys.keys() != DISABLED.keys()
            or keys["steam"] not in choices or keys["refresh"] not in choices
            or keys["sleep"] not in ("off", "start-select-b")
            or keys["steam"] == keys["refresh"] != "off"):
        raise ProfileError("Choose distinct, supported controller shortcuts.")
    if not binding and automation_enabled(profile):
        raise ProfileError("Link one detected controller before enabling wake launch or shortcuts.")


def _record(profile):
    if (not isinstance(profile, dict) or set(profile) - FIELDS
            or not (FIELDS - OPTIONS - {"colorway"}).issubset(profile)):
        raise ProfileError("Controller labels have an unsupported format. The saved file was left unchanged.")
    # Older version 1 labels lack a finish. Normalize in memory until an explicit save.
    profile = {"colorway": None, **_normalize_model(profile)}
    identity = profile["id"]
    try:
        if not isinstance(identity, str) or str(UUID(identity)) != identity:
            raise ValueError
    except (ValueError, AttributeError):
        raise ProfileError("A controller label has an invalid ID. The saved file was left unchanged.") from None
    if not _text_matches(_MODEL, profile["model_id"]):
        raise ProfileError("Choose a controller model, or choose the unidentified controller option.")
    finish = profile["colorway"]
    if finish is not None:
        choices = controller_catalog.get(profile["model_id"])["colorways"]
        if not _text_matches(_MODEL, finish) or not any(choice["id"] == finish for choice in choices):
            raise ProfileError("Choose a finish listed for this controller model or leave it unspecified.")
    nickname = profile["nickname"]
    if (not isinstance(nickname, str) or not nickname.strip() or len(nickname) > 80
            or not nickname.isprintable()):
        raise ProfileError("Use a controller name of 1 to 80 printable characters.")
    if not isinstance(profile["color"], str) or profile["color"] not in COLORS:
        raise ProfileError("Choose one of the named controller colors.")
    _player(profile["preferred_player"])
    _binding(profile["binding"])
    _options(profile)
    _player(profile["steam_player"])
    stamp = profile["steam_confirmed_at"]
    if profile["steam_player"] is None:
        if stamp is not None:
            raise ProfileError("A Steam player check must include both the player and its date.")
    else:
        if not _text_matches(_STAMP, stamp):
            raise ProfileError("A Steam player check must include both the player and its date.")
        try:
            datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            raise ProfileError("The saved Steam player check has an invalid date.") from None
    return deepcopy(profile)


def _validate(data):
    if (not isinstance(data, dict) or set(data) != {"version", "profiles"}
            or type(data["version"]) is not int or data["version"] != VERSION):
        raise ProfileError("Controller labels have an unsupported version. The saved file was left unchanged.")
    profiles = data["profiles"]
    if not isinstance(profiles, list) or len(profiles) > MAX_PROFILES:
        raise ProfileError("The controller label list is invalid or too large. The saved file was left unchanged.")
    checked = [_record(profile) for profile in profiles]
    ids = set()
    bindings = set()
    for profile in checked:
        if profile["id"] in ids:
            raise ProfileError("Two controller labels use the same ID. The saved file was left unchanged.")
        ids.add(profile["id"])
        if profile["binding"] is not None:
            key = tuple(sorted(profile["binding"].items()))
            if key in bindings:
                raise ProfileError("That connection is already linked to another controller. Edit or unlink its existing label first.")
            bindings.add(key)
    return checked


def _regular(file):
    try:
        info = file.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode):
        raise ProfileError("Controller labels must be a regular file, not a symbolic link. The file was left unchanged.")
    if info.st_size > MAX_BYTES:
        raise ProfileError("The controller label file is too large. The file was left unchanged.")
    return True


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProfileError("Controller labels contain duplicate fields. The file was left unchanged.")
        result[key] = value
    return result


def load():
    """Read labels without creating directories, lock files, or hardware state."""
    file = path()
    if not _regular(file):
        return []
    try:
        descriptor = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return []
    with os.fdopen(descriptor, "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ProfileError("Controller labels must be a small, regular file. The file was left unchanged.")
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ProfileError("The controller label file is too large. The file was left unchanged.")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ProfileError("Controller labels could not be read. The saved file was left unchanged.") from None
    return _validate(data)


def snapshot():
    profiles = load()
    return profiles, config.revision(profiles)


def _write(profiles):
    file = path()
    checked = _validate({"version": VERSION, "profiles": profiles})
    encoded = (json.dumps({"version": VERSION, "profiles": checked}, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if len(encoded) > MAX_BYTES:
        raise ProfileError("Too many controller labels to save. Remove an unused label first.")
    _regular(file)
    file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=file.parent, prefix=".controller-labels-", mode="wb", delete=False) as out:
        temporary = Path(out.name)
        try:
            os.fchmod(out.fileno(), 0o600)
            out.write(encoded)
            out.flush()
            os.fsync(out.fileno())
            _regular(file)
            os.replace(temporary, file)
        finally:
            temporary.unlink(missing_ok=True)


def _current(expected_revision):
    profiles, revision = snapshot()
    if expected_revision != revision:
        raise config.SettingsConflict("Controller labels changed in another window. Reload controller labels and try again.")
    return profiles


def _index(profiles, profile_id):
    index = next((number for number, profile in enumerate(profiles) if profile["id"] == profile_id), None)
    if index is None:
        raise config.SettingsConflict("This controller label is no longer available. Reload controller labels and try again.")
    return index


def save(changes, *, profile_id=None, expected_revision, blocking=True):
    """Save local labels using the revision the caller actually reviewed."""
    if not isinstance(changes, dict) or not set(changes).issubset(EDITABLE):
        raise ProfileError("Only controller preferences can be edited here.")
    changes = _normalize_model(changes)
    with config.transaction(blocking=blocking):
        profiles = _current(expected_revision)
        if profile_id is None:
            profile = {"id": str(uuid4()), "model_id": "unknown", "colorway": None, "nickname": "My controller",
                       "color": "blue", "preferred_player": None, "binding": None,
                       "steam_player": None, "steam_confirmed_at": None}
            index = len(profiles)
        else:
            index = _index(profiles, profile_id)
            profile = deepcopy(profiles[index])
        if "model_id" in changes and changes["model_id"] != profile["model_id"]:
            profile["colorway"] = None
        if "binding" in changes and changes["binding"] != profile["binding"] and profile["binding"]:
            profile.pop("connection_type", None)
        different = (any(key in changes and changes[key] != profile[key] for key in ("model_id", "binding"))
                     or ("connection_type" in changes
                         and changes["connection_type"] != profile.get("connection_type", "auto")))
        if different:
            # Never transfer a wake or suspend shortcut to another pad implicitly.
            profile.pop("wake_launch", None)
            profile.pop("shortcuts", None)
        if different or changes.get("preferred_player", profile["preferred_player"]) != profile["preferred_player"]:
            profile.update(steam_player=None, steam_confirmed_at=None)
        profile.update(deepcopy(changes))
        if isinstance(profile["nickname"], str):
            profile["nickname"] = profile["nickname"].strip()
        profile = _record(profile)
        if index == len(profiles):
            profiles.append(profile)
        else:
            profiles[index] = profile
        _write(profiles)
        return deepcopy(profile), config.revision(profiles)


def delete(profile_id, *, expected_revision, blocking=True):
    """Remove only the saved label; keep device setup and Steam unchanged."""
    with config.transaction(blocking=blocking):
        profiles = _current(expected_revision)
        del profiles[_index(profiles, profile_id)]
        _write(profiles)
        return config.revision(profiles)


def confirm_steam_player(profile_id, player_or_None, *, expected_revision, blocking=True):
    """Record an explicit manual check, never an inferred or live Steam slot."""
    player = _player(player_or_None)
    with config.transaction(blocking=blocking):
        profiles = _current(expected_revision)
        index = _index(profiles, profile_id)
        profile = profiles[index]
        profile["steam_player"] = player
        profile["steam_confirmed_at"] = (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                                         if player is not None else None)
        _write(profiles)
        return deepcopy(profile), config.revision(profiles)
