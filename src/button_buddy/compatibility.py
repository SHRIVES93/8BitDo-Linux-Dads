"""Reviewed field observations. USB identities describe modes, not unique models."""
from typing import NamedTuple


class Observation(NamedTuple):
    name: str
    setup: str
    wake: str
    tv: str


# Source and limitations in docs/hardware-notes.md. No wake decisions use this data.
CATALOG = {
    "2dc8:2031": Observation("8BitDo XInput gamepad", "CachyOS, Plasma, 2.4 GHz, v0.19.0",
                             "Unverified", "Automatic reconnect worked. Xbox/Guide/Home tap watcher unverified."),
    "2dc8:3109": Observation("8BitDo Pro 3 Receiver", "CachyOS, Plasma, Genesys hub",
                             "No wake reported on this hub", "Unverified here. See 2dc8:310b for direct USB."),
    "2dc8:310b": Observation("8BitDo Pro 3 Receiver (active)", "CachyOS, Plasma, direct 2.4 GHz, XInput",
                             "Resumed with shared hub wake enabled. Source uncertain.",
                             "Home restored the picture after reboot. HDMI audio remains inconsistent."),
    "28de:1304": Observation("Steam Controller Puck", "CachyOS, Plasma, Terminus hub",
                             "Wake reported with hub wake enabled", "Unverified"),
}


def lookup(identity):
    item = CATALOG.get(identity.lower())
    if item is None:
        return "No field report for this USB ID yet. Test input, TV and wake separately."
    return f"{item.name} · {item.setup}\nPC wake — {item.wake}\nTV — {item.tv}"


def matrix():
    yield "| USB ID | Device | Reported setup | PC wake | TV refresh |"
    yield "| --- | --- | --- | --- | --- |"
    for key, item in CATALOG.items():
        yield "| " + " | ".join((key, *item)) + " |"
