"""Read HDMI source physical addresses without exposing display identifiers."""
from pathlib import Path
import re


DRM = Path("/sys/class/drm")
_HDMI_OUI = b"\x03\x0c\x00"  # HDMI Licensing, least significant octet first


def valid_address(text):
    """A source has a nonzero path followed only by zero padding."""
    if not isinstance(text, str) or not re.fullmatch(r"[0-9a-fA-F](?:\.[0-9a-fA-F]){3}", text):
        return False
    path = text.replace(".", "").lower()
    return path not in ("0000", "ffff") and "0" not in path.rstrip("0")


def _address(data):
    if len(data) < 128 or not data.startswith(b"\x00\xff\xff\xff\xff\xff\xff\x00"):
        return None
    if len(data) != 128 * (1 + data[126]) or sum(data[:128]) % 256:
        return None
    found = set()
    for start in range(128, len(data), 128):
        block = data[start:start + 128]
        if sum(block) % 256:
            return None
        if block[0] != 0x02 or block[1] < 3 or not block[2]:
            continue  # No CTA data block collection.
        end = block[2]  # First detailed timing, excluding the checksum.
        if not 4 <= end <= 127:
            return None
        pos = 4
        while pos < end:
            tag, size = block[pos] >> 5, block[pos] & 31
            pos += 1
            if pos + size > end:
                return None
            payload = block[pos:pos + size]
            pos += size
            if tag == 3 and payload.startswith(_HDMI_OUI):
                address = ".".join(payload[3:5].hex())
                if not valid_address(address):
                    return None
                found.add(address)
    return found.pop() if len(found) == 1 else None


def addresses():
    """Return unambiguous source addresses keyed by connected HDMI-A port."""
    try:
        ports = sorted(DRM.iterdir())
    except OSError:
        return {}
    result = {}
    for port in ports:
        if not re.fullmatch(r"card[0-9]+-HDMI-A-[0-9]+", port.name):
            continue
        try:
            if (port / "status").read_text(encoding="ascii").strip() != "connected":
                continue
            address = _address((port / "edid").read_bytes())
        except (OSError, UnicodeError):
            continue
        if address:
            result[port.name] = address
    return result
