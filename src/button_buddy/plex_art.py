"""Local Steam library covers for Plex. No image downloads or graphics dependencies."""
import hashlib
from math import isqrt, sin
import os
from pathlib import Path
from random import Random
import struct
import tempfile
import zlib

# Pixel dimensions before nearest-neighbor scaling. Steam overlays its own title on the hero.
_SIZES = {"": (230, 86, 4), "p": (150, 225, 4), "_hero": (384, 124, 5), "_pudgypad": (64, 64, 4)}
_PALETTE = bytes.fromhex("100f21 211937 392458 63376c a54672 e75a68 ff8651 ffbe49 fff4d7")
_TITLE = (
    "####. #.... ##### #...#",
    "#...# #.... #.... #...#",
    "#...# #.... #.... .#.#.",
    "####. #.... ####. ..#..",
    "#.... #.... #.... .#.#.",
    "#.... #.... #.... #...#",
    "#.... ##### ##### #...#",
)


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def _title(rows, left, top, size):
    for dx, dy, ink in ((1, 2, 0), (0, 0, 8)):
        for i, row in enumerate(_TITLE):
            for j, char in enumerate(row):
                if char == "#":
                    x, y = left + j * size + dx, top + i * size + dy
                    for line in rows[y:y + size]:
                        line[x:x + size] = bytes([7 if j >= 18 and ink else ink]) * size


def _render(slot):
    """Draw a sunset above three mountain ridges, with a pixel title on the two covers."""
    w, h, scale = _SIZES[slot]
    if slot == "_pudgypad":
        rows = [bytearray([1] * w) for _ in range(h)]
        for y in range(12, 52):
            n = (40 - abs(2 * y - 63)) * 4 // 5
            rows[y][19:19 + n] = bytes([7]) * n
    else:
        x0, horizon, r = (75, 115, 50) if slot == "p" else (w * 3 // 4, h * 2 // 3, h // 3)
        rows = [bytearray([1 + min(4, y * 5 // horizon)] * w) for y in range(h)]
        stars = Random(8)
        for i in range(w // 4):
            rows[stars.randrange(horizon // 2)][stars.randrange(w)] = 8 if i % 4 else 6
        for y in range(horizon - r * 3 // 2, horizon):
            dy = y - (horizon - r // 2)
            if dy > 0 and dy % 5 == 0:
                continue
            dx = isqrt(r * r - dy * dy)
            rows[y][x0 - dx:x0 + dx] = bytes([7 if dy < 0 else 6]) * (2 * dx)
        for layer in range(3):
            for x in range(w):
                ridge = sin(x / 14 + layer * 2) + sin(x / 5 + layer) / 3 + sin(x * 2) / 9
                top = horizon + int((layer - .5 + ridge * .7) * r / 3)
                for y in range(top, h):
                    rows[y][x] = 2 - layer
        if slot == "p":
            _title(rows, 18, 155, 5)
        elif slot == "":
            _title(rows, 16, 29, 4)
    pixels = [bytes([c]) * scale for c in range(len(_PALETTE) // 3)]
    raw = b"".join((b"\0" + b"".join(pixels[c] for c in row)) * scale for row in rows)
    header = struct.pack(">IIBBBBB", w * scale, h * scale, 8, 3, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"PLTE", _PALETTE)
            + _chunk(b"IDAT", zlib.compress(raw)))


def icon(config_dir: Path, appid: int) -> Path:
    return config_dir / "grid" / f"{appid}_pudgypad.png"


def _stamp(path, inode, data):
    # Bind the checksum to this file, so replacing it with a copy counts as a user edit.
    digest = hashlib.sha256(f"{path.name}/{inode}".encode() + data).hexdigest().encode()
    return _chunk(b"tEXt", b"Software\0PudgyPad " + digest) + _chunk(b"IEND", b"")


def _owned(path):
    if path.is_symlink() or not path.is_file():
        return False
    info = path.stat()
    if info.st_size > 65536 or info.st_nlink != 1:
        return False
    data = path.read_bytes()
    payload = data[:-len(_stamp(path, info.st_ino, b""))]
    return data == payload + _stamp(path, info.st_ino, payload)


def _review(grid, appid, include_icon):
    if grid.parent.resolve(strict=True) != grid.parent or grid.is_symlink():
        raise ValueError
    existing = {file.stem.lower() for file in grid.iterdir()} if grid.exists() else set()
    managed, missing = [], []
    for slot in _SIZES:
        if slot == "_pudgypad" and not include_icon:
            continue
        path = grid / f"{appid}{slot}.png"
        if _owned(path):
            managed.append(slot)
        elif path.stem not in existing:
            missing.append(slot)
        elif slot == "_pudgypad" and (path.is_symlink() or not path.is_file()):
            raise ValueError
    if managed:
        return dict(state="managed", slots=managed, missing=missing,
                    detail="Remove only unchanged PudgyPad artwork for Plex HTPC.")
    if missing:
        return dict(state="available", slots=missing,
                    detail="Add retro sunset artwork to empty Plex HTPC slots. Keep existing images.")
    return dict(state="already", detail="Steam already has artwork for Plex HTPC. Your images stay in place.")


def inspect(config_dir, appid, *, include_icon=True):
    if type(appid) is not int or not 0 < appid <= 0xFFFFFFFF:
        return dict(state="unavailable", detail="Check the Steam shortcut for Plex HTPC.")
    try:
        return _review(config_dir / "grid", appid, include_icon)
    except (OSError, ValueError, RuntimeError):
        return dict(state="unavailable", detail="Check Steam’s artwork folder. PudgyPad needs a direct path.")


def apply(config_dir, appid, undo, *, include_icon=True):
    """Add only empty slots and remove only our unedited PNGs. Each file stands alone."""
    grid = config_dir / "grid"
    try:
        plan = inspect(config_dir, appid, include_icon=include_icon)
        # A manually removed shortcut can leave a subset of the artwork behind.
        slots = (plan["slots"] if plan["state"] == ("managed" if undo else "available")
                 else plan.get("missing", []) if not undo else [])
        if not slots:
            return "Plex artwork left unchanged."
        if not undo:
            grid.mkdir(mode=0o700, exist_ok=True)
        for slot in slots:
            path = grid / f"{appid}{slot}.png"
            if undo:
                if _owned(path):
                    path.unlink()
            else:
                with tempfile.NamedTemporaryFile(dir=grid) as out:
                    data = _render(slot)
                    out.write(data + _stamp(path, os.fstat(out.fileno()).st_ino, data))
                    out.flush()
                    os.link(out.name, path)
    except OSError:
        return "Couldn’t finish updating Plex artwork. Check Steam’s artwork folder and try again."
    return "Removed PudgyPad artwork for Plex." if undo else "Added Plex artwork to empty slots."
