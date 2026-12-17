"""Edit a single Plex HTPC shortcut while native Steam is closed.

Only accept the binary KeyValues subset used by shortcuts.vdf. Splice one
record in or out so unrelated fields, encodings and tags stay byte-for-byte
intact. The caller selects the account and checks Steam is stopped.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
import zlib

_NAME = b"Plex HTPC"
_EXE = b'"/usr/bin/flatpak"'
_FLATPAK = b"tv.plex.PlexHTPC"
# Steam's non-Steam grid key includes the quotes stored around the executable.
APPID = zlib.crc32(_EXE + _NAME) | 0x80000000
_HEADER = b"\x00shortcuts\x00"
_END = b"\x08\x08"
_MAX_BYTES = 8 * 1024 * 1024
_STALE = "Steam shortcuts changed. Recheck Plex HTPC before continuing."


def _shortcut(icon):
    return {
        b"appid": APPID, b"AppName": _NAME, b"Exe": _EXE, b"StartDir": b'"/usr/bin"',
        b"icon": os.fsencode(icon), b"ShortcutPath": b"", b"LaunchOptions": b"run " + _FLATPAK,
        b"IsHidden": 0, b"AllowDesktopConfig": 1, b"AllowOverlay": 1, b"OpenVR": 0,
        b"Devkit": 0, b"DevkitGameID": b"", b"DevkitOverrideAppID": 0, b"LastPlayTime": 0,
        b"FlatpakAppID": _FLATPAK, b"sortas": b"", b"tags": {},
    }


def _encode(index, fields):
    record = bytearray(b"\x00" + str(index).encode("ascii") + b"\x00")
    for key, value in fields.items():
        if isinstance(value, int):
            record.extend(b"\x02" + key + b"\x00" + value.to_bytes(4, "little"))
        elif isinstance(value, bytes):
            record.extend(b"\x01" + key + b"\x00" + value + b"\x00")
        else:
            record.extend(b"\x00tags\x00\x08")
    return bytes(record) + b"\x08"


def _string(data, pos):
    end = data.index(b"\x00", pos)
    return data[pos:end], end + 1


def _fields(data, pos, nested=False):
    fields = {}
    while pos < len(data):
        kind = data[pos]
        if kind == 8:
            return fields, pos + 1
        key, pos = _string(data, pos + 1)
        key = key.lower()
        if not key or key in fields or len(fields) >= 4096:
            raise ValueError
        if kind == 0 and not nested:
            fields[key], pos = _fields(data, pos, nested=True)
        elif kind == 1:
            fields[key], pos = _string(data, pos)
        elif kind == 2 and pos + 4 <= len(data):
            fields[key] = int.from_bytes(data[pos:pos + 4], "little")
            pos += 4
        else:
            raise ValueError
    raise ValueError


def _entries(data):
    if not data.startswith(_HEADER) or not data.endswith(_END):
        raise ValueError
    pos = len(_HEADER)
    seen = set()
    while pos < len(data) - 2:
        start = pos
        if data[pos] != 0:
            raise ValueError
        key, pos = _string(data, pos + 1)
        if not key.isdigit() or len(key) > 9 or int(key) in seen:
            raise ValueError
        seen.add(int(key))
        fields, pos = _fields(data, pos)
        if (not isinstance(fields.get(b"appid"), int)
                or not all(isinstance(fields.get(k), bytes) for k in (b"appname", b"exe"))
                or not all(isinstance(fields.get(k, b""), bytes) for k in (b"launchoptions", b"flatpakappid"))):
            raise ValueError
        yield int(key), fields, start, pos
    if pos != len(data) - 2:
        raise ValueError


def _read(path):
    folder = path.parent
    if (folder.resolve(strict=True) != folder or not folder.is_dir()
            or folder.stat().st_uid != os.geteuid()):
        raise ValueError
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_nlink != 1 or info.st_size > _MAX_BYTES):
            raise ValueError
        data = stream.read(_MAX_BYTES + 1)
        if len(data) != info.st_size:
            raise ValueError
        return data


def _match(fields):
    """A name or wrapper can block a duplicate without identifying a safe artwork target."""
    exe = os.path.basename(fields[b"exe"].strip(b' "')).lower()
    options = fields.get(b"launchoptions", b"").lower()
    app = _FLATPAK.lower()
    genuine = (exe in (b"plexhtpc", b"plex-htpc", app)
               or fields.get(b"flatpakappid", b"").lower() == app
               or (exe == b"flatpak" and app in options.replace(b'"', b"").replace(b"'", b"").split()))
    possible = app in options or re.search(br"\bplex[ _-]*htpc\b", fields[b"appname"].lower())
    return genuine, possible


def _review(config_dir, icon):
    path = config_dir / "shortcuts.vdf"
    if not icon.is_absolute() or b"\x00" in os.fsencode(icon):
        raise ValueError
    old = _read(path)
    data = _HEADER + _END if old is None else old
    expected = _shortcut(icon)
    canonical = {k.lower(): v for k, v in expected.items()}
    highest = -1
    ids = []
    matches = []
    for index, fields, start, end in _entries(data):
        highest = max(highest, index)
        appid = fields[b"appid"]
        ids.append(appid)
        genuine, possible = _match(fields)
        if genuine or possible:
            # Steam changes field order, key case and the last-played timestamp.
            # Leave even minor customizations such as tags or sort order alone.
            if isinstance(fields.get(b"lastplaytime"), int):
                fields[b"lastplaytime"] = 0
            fields.setdefault(b"sortas", b"")
            matches.append((appid, genuine, fields == canonical, start, end))

    checksum = hashlib.sha256(os.fsencode(path) + b"\0" + os.fsencode(icon) + b"\0" + data).hexdigest()
    if matches:
        appid, genuine, ours, start, end = matches[0]
        # Only target unique non-Steam grid keys. A regular Steam game can
        # own an ID with the high bit clear even if a shortcut also uses it.
        if len(matches) != 1 or not genuine or appid < 0x80000000 or ids.count(appid) != 1:
            appid = None
        if ours and appid == APPID:
            plan = dict(state="managed", detail="PudgyPad added Plex HTPC to Steam.",
                        appid=APPID, checksum=checksum)
            return plan, old, data[:start] + data[end:]
        return dict(state="already", detail="An existing Plex HTPC shortcut is in Steam. Keep or edit it there.",
                    appid=appid, checksum=checksum), old, None
    if APPID in ids or highest == 999999999:
        raise ValueError
    new = data[:-2] + _encode(highest + 1, expected) + _END
    if len(new) > _MAX_BYTES:
        raise ValueError
    return dict(state="available", detail="Add Plex HTPC to your Steam library for Big Picture.",
                appid=APPID, checksum=checksum), old, new


def inspect(config_dir: Path, icon: Path):
    try:
        return _review(config_dir, icon)[0]
    except (OSError, ValueError, RuntimeError):
        return dict(state="unavailable", appid=None,
                    detail="PudgyPad can’t safely update this shortcut file. Check your library in Steam.")


def _stage(folder, data, suffix):
    with tempfile.NamedTemporaryFile(dir=folder, prefix="shortcuts.vdf.pudgypad-",
                                     suffix=suffix, delete=False) as output:
        path = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
    return path


def apply(config_dir: Path, icon: Path, plan, undo):
    try:
        fresh, old, new = _review(config_dir, icon)
    except (OSError, ValueError, RuntimeError):
        raise ValueError(_STALE) from None
    if fresh != plan or fresh["state"] != ("managed" if undo else "available"):
        raise ValueError(_STALE)
    path = config_dir / "shortcuts.vdf"
    staged = _stage(config_dir, new, ".tmp")
    try:
        if old is None:
            os.link(staged, path)  # Never replace a file created after review.
        else:
            _stage(config_dir, old, ".bak")
            if _read(path) != old:
                raise ValueError(_STALE)
            os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)
    if _read(path) != new:
        raise RuntimeError("Couldn’t verify the shortcut file. Check your Steam library before trying again.")
