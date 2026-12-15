"""Check local power-on support and prepare opt-in hardware field reports."""
import argparse
import json
import os
from pathlib import Path
import re

from . import ROOT, compatibility, power_on, system_report

RESULTS = ("untested", "pass", "fail", "uncertain")
WAKE = ("untested", "controller-journal", "fallback-journal", "uncertain")
OUTCOMES = ("receiver_link", "steam_input", "tv_refresh", "audio", "big_picture_once")
LABELS = ("controller", "distribution", "desktop", "mode")
OPTIONAL = ("firmware", "receiver_firmware", "systemd", "driver")
CHOICES = {
    "session": ("wayland", "x11", "other"),
    "connection": ("receiver", "wired", "bluetooth"),
    "usb_path": ("direct", "hub", "unknown", "none"),
    "steam": ("native", "flatpak", "absent"),
}
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .()+-]{0,51}")
USB_ID = re.compile(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{4}")
ADDRESS = re.compile(r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}|(?:[0-9a-fA-F]{2}-){5}[0-9a-fA-F]{2}")


def draft(version):
    info = {key: None for key in (*LABELS, *OPTIONAL, *CHOICES, "usb_id")}
    trial = {key: "untested" for key in ("pc_wake", *OUTCOMES)}
    return {"version": version, **info, "trials": [trial.copy(), trial.copy()]}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_fields(items):
    data = dict(items)
    require(len(data) == len(items), "duplicate JSON field")
    return data


def validate(data):
    """Fail closed on extra fields. Keep error messages independent of supplied values."""
    require(type(data) is dict and data.keys() == draft("").keys(), "use the original report fields")
    require(isinstance(data["version"], str) and
            re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?", data["version"]),
            "enter the tested version, e.g. 0.18.0")
    for key in (*LABELS, *OPTIONAL):
        value = data[key]
        if value is None and key in OPTIONAL:
            continue
        require(isinstance(value, str) and LABEL.fullmatch(value) and not ADDRESS.search(value),
                f"enter a short product label for {key} without addresses or markup")
    for key, allowed in CHOICES.items():
        require(data[key] in allowed, f"choose {key} from {', '.join(allowed)}")
    identity = data["usb_id"]
    require(identity is None or isinstance(identity, str) and USB_ID.fullmatch(identity),
            "use a USB vendor:product ID or null")
    if data["connection"] == "bluetooth":
        require(identity is None and data["usb_path"] == "none", "Bluetooth requires null usb_id and none usb_path")
    else:
        require(data["usb_path"] != "none", "record the USB path as direct, hub or unknown")
    if data["connection"] != "receiver":
        require(data["receiver_firmware"] is None, "only record receiver firmware when using a receiver")

    trials = data["trials"]
    require(isinstance(trials, list) and len(trials) == 2, "keep both trial entries")
    for number, trial in enumerate(trials, start=1):
        require(type(trial) is dict and set(trial) == {"pc_wake", *OUTCOMES}, f"check trial {number} fields")
        require(trial["pc_wake"] in WAKE, f"trial {number} pc_wake must be one of {', '.join(WAKE)}")
        for key in OUTCOMES:
            require(trial[key] in RESULTS, f"trial {number} {key} must be one of {', '.join(RESULTS)}")
        if data["connection"] != "receiver":
            require(trial["receiver_link"] == "untested", "only a receiver can have a receiver link result")
        if data["steam"] == "absent":
            require(trial["steam_input"] == trial["big_picture_once"] == "untested",
                    "leave Steam results untested without Steam")
    require(any(result != "untested" for trial in trials for result in trial.values()),
            "record at least one observation")
    return data


def load(path):
    with path.open("rb") as stream:
        raw = stream.read(8193)
    require(len(raw) <= 8192, "report exceeds 8 KiB")
    return validate(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields))


def matrix(reports):
    yield ("| Build | Controller / mode | Connection / USB | Desktop / Steam | Trial | "
           "Receiver | PC wake | Steam input | TV refresh | Audio | Big Picture once |")
    yield "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"
    for item in reports:
        platform = " ".join(item[key] for key in ("distribution", "desktop", "session", "steam"))
        if item["systemd"]:
            platform += " systemd " + item["systemd"]
        device = " ".join(item[key] for key in ("controller", "mode"))
        if item["firmware"]:
            device += " FW " + item["firmware"]
        path = " ".join(item[key] for key in ("connection", "usb_path", "usb_id") if item[key] and item[key] != "none")
        if item["receiver_firmware"]:
            path += " FW " + item["receiver_firmware"]
        if item["driver"]:
            path += " " + item["driver"]
        for i, trial in enumerate(item["trials"], 1):
            row = [item["version"], device, path, platform, str(i), trial["receiver_link"], trial["pc_wake"]]
            row.extend(trial[key] for key in OUTCOMES[1:])
            yield "| " + " | ".join(row) + " |"


def register(commands):
    parser = commands.add_parser("hardware", help="check motherboard support and offline hardware reports")
    configure(parser)


def configure(parser):
    parser.set_defaults(handler=lambda args: handle(parser, args))
    commands = parser.add_subparsers(dest="action", required=True)
    power = commands.add_parser("power-on", help="check documented USB power-on support after shutdown")
    power.add_argument("--json", action="store_true", help="print the local motherboard and BIOS assessment")
    catalog = commands.add_parser("list", help="show reviewed USB observations, optionally for one ID")
    catalog.add_argument("identity", nargs="?")
    new = commands.add_parser("new", help="create a private draft without overwriting any file")
    new.add_argument("path", type=Path)
    system_new = commands.add_parser("system-new", help="create an untested whole-system draft without probing hardware")
    system_new.add_argument("path", type=Path)
    system_check = commands.add_parser("system-check", help="validate a manually completed whole-system report or draft")
    system_check.add_argument("path", type=Path)
    system_check.add_argument("--require-result", action="store_true", help="require a finding before manual contribution review")
    for name in ("check", "matrix"):
        command = commands.add_parser(name, help="validate reports" if name == "check" else "validate and print Markdown")
        command.add_argument("paths", nargs="+", type=Path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    configure(parser)
    handle(parser, parser.parse_args(argv))


def handle(parser, args):
    try:
        if args.action == "power-on":
            data = power_on.report()
            print(json.dumps(data, indent=2) if args.json else power_on.describe(data))
            return
        if args.action == "list":
            print(compatibility.lookup(args.identity) if args.identity else "\n".join(compatibility.matrix()))
            return
        if args.action == "system-new":
            version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
            system_report.write_draft(args.path, version)
            print("Untested system draft saved locally. See docs/hardware-notes.md#system-capability-reports. Review before sharing.")
            return
        if args.action == "system-check":
            system_report.load(args.path, require_result=args.require_result)
            print("System report structure checked. This does not verify hardware or privacy; review before sharing.")
            return
        if args.action == "new":
            version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
            with open(args.path, "x", encoding="utf-8", opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
                stream.write(json.dumps(draft(version), indent=2) + "\n")
            print("Draft created. See docs/hardware-notes.md for the checklist. Review before sharing.")
            return
        reports = [load(path) for path in args.paths]
        if args.action == "matrix":
            print("\n".join(matrix(reports)))
        else:
            print(f"Checked {len(reports)} report(s). Review for personal data before sharing.")
    except FileExistsError:
        parser.error("choose a new filename to avoid overwriting a report")
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        parser.error("check file permissions and UTF-8 JSON syntax")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
