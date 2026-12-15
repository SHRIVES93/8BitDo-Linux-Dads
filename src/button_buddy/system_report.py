"""Manual, private reports for one living-room build and configuration.

Creating or validating a report never inspects the host, tests hardware, changes
settings or submits data. A valid report is not a compatibility certification.
The older controller field-report format and observation history are separate.
"""
from datetime import date
import ipaddress
import json
import os
from pathlib import Path
import re


SCHEMA = 1
MAX_BYTES = 32768
STATUSES = ("not_tested", "works", "intermittent", "fails", "unsupported")
BASES = ("unknown", "observation", "documentation", "precheck")
CHANGE_FLAGS = ("yes", "no", "unknown")
CAPABILITIES = (
    "wol_sleep", "wol_shutdown",
    "usb_power_sleep", "usb_power_shutdown",
    "usb_wake_sleep", "usb_wake_shutdown",
    "cec_tv_power", "cec_input_switch", "cec_pc_wake_sleep", "cec_pc_wake_shutdown",
    "remote_power_button_shutdown",
)
HARDWARE_FIELDS = {
    "system": ("cpu_model", "power_supply_model"),
    "motherboard": ("vendor", "model", "revision", "bios_version", "bios_date"),
    "network": ("model", "revision", "pci_or_usb_id", "connection", "driver", "driver_version", "firmware"),
    "usb": ("controller_model", "controller_firmware", "receiver_model", "receiver_firmware",
            "usb_id", "host_controller", "port", "hub_model"),
    "display": ("gpu_model", "graphics_driver", "tv_model", "tv_firmware", "av_receiver_or_soundbar_model",
                "av_receiver_or_soundbar_firmware", "cec_adapter", "connection_path"),
    "power_button": ("model", "connection"),
}
SOFTWARE_FIELDS = ("distribution", "kernel", "desktop", "session", "sleep_mode", "systemd", "installation")
CHOICES = {
    "network.connection": ("onboard", "pcie", "usb", "other", "unknown"),
    "software.session": ("wayland", "x11", "gaming_mode", "tty", "other", "unknown"),
    "software.sleep_mode": ("deep", "s2idle", "other", "unknown"),
    "software.installation": ("native", "home", "appimage", "source", "other", "unknown"),
}
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?")
USB_ID = re.compile(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{4}")
ADDRESS = re.compile(r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}|(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}")
HOSTNAME = re.compile(r"\b(?:[a-z0-9][a-z0-9-]*\.)+(?:local|lan|internal|home)\b", re.IGNORECASE)
IPV6_TOKEN = re.compile(r"[0-9a-fA-F:]+(?:%[A-Za-z0-9._-]+)?")


def draft(version):
    """Return an untested draft using only the version supplied by the caller."""
    return {
        "schema": SCHEMA, "kind": "system", "version": version,
        "source_commit": "unknown", "test_date": "unknown",
        "hardware": {group: {key: "unknown" for key in fields} for group, fields in HARDWARE_FIELDS.items()},
        "software": {key: "unknown" for key in SOFTWARE_FIELDS},
        "changes": {"bios": "unknown", "os": "unknown", "add_on_hardware": "unknown", "details": "unknown"},
        "results": {key: {"status": "not_tested", "basis": "unknown", "evidence": "unknown"}
                    for key in CAPABILITIES},
    }


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _fields(value, expected, label):
    _require(type(value) is dict and value.keys() == set(expected), f"use the original {label} fields")


def _has_address(value):
    if ADDRESS.search(value) or HOSTNAME.search(value) or "://" in value or "@" in value:
        return True
    for token in IPV6_TOKEN.findall(value):
        if token.count(":") < 2:
            continue
        try:
            ipaddress.IPv6Address(token.split("%", 1)[0])
        except ValueError:
            continue
        return True
    return False


def _text(value, label, limit=120):
    _require(isinstance(value, str) and 1 <= len(value) <= limit and value == value.strip()
             and all(32 <= ord(character) <= 126 for character in value)
             and not any(character in value for character in "<>[]{}|`\\")
             and not _has_address(value),
             f"use short reviewed text for {label} without addresses, URLs or markup")


def _date(value, label):
    if value == "unknown":
        return
    _require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
             f"use YYYY-MM-DD or unknown for {label}")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"use a calendar date or unknown for {label}") from None


def validate(report, *, require_result=False):
    """Validate drafts or findings without inferring any result or overall support.

    ``require_result`` additionally requires at least one recorded outcome. It
    does not establish that evidence is true, complete, private or reviewed.
    """
    _fields(report, draft("").keys(), "system report")
    _require(type(report["schema"]) is int and report["schema"] == SCHEMA and report["kind"] == "system",
             "use a supported system report schema and kind")
    _require(isinstance(report["version"], str) and VERSION.fullmatch(report["version"]),
             "enter the tested Button Buddy version, e.g. 0.32.0")
    _require(report["source_commit"] == "unknown" or isinstance(report["source_commit"], str)
             and re.fullmatch(r"[0-9a-f]{40}", report["source_commit"]),
             "use an exact source commit or unknown")
    _date(report["test_date"], "test_date")
    _fields(report["hardware"], HARDWARE_FIELDS, "hardware")
    for group, fields in HARDWARE_FIELDS.items():
        values = report["hardware"][group]
        _fields(values, fields, group)
        for key in fields:
            _text(values[key], group + "." + key)
    _date(report["hardware"]["motherboard"]["bios_date"], "bios_date")
    identity = report["hardware"]["usb"]["usb_id"]
    _require(identity == "unknown" or USB_ID.fullmatch(identity), "use a USB vendor:product ID or unknown")
    _fields(report["software"], SOFTWARE_FIELDS, "software")
    for key in SOFTWARE_FIELDS:
        _text(report["software"][key], "software." + key)
    for field, choices in CHOICES.items():
        group, key = field.split(".")
        value = report["software"][key] if group == "software" else report["hardware"][group][key]
        _require(value in choices, f"choose {field} from {', '.join(choices)}")
    _fields(report["changes"], ("bios", "os", "add_on_hardware", "details"), "changes")
    for key in ("bios", "os", "add_on_hardware"):
        _require(report["changes"][key] in CHANGE_FLAGS, f"choose yes, no or unknown for changes.{key}")
    _text(report["changes"]["details"], "changes.details", 500)
    if "yes" in (report["changes"][key] for key in ("bios", "os", "add_on_hardware")):
        _require(report["changes"]["details"].lower() != "unknown" and len(report["changes"]["details"]) >= 12,
                 "describe the BIOS, OS or added-hardware changes")
    _fields(report["results"], CAPABILITIES, "capability results")
    claimed = False
    for key in CAPABILITIES:
        result = report["results"][key]
        _fields(result, ("status", "basis", "evidence"), key)
        _require(result["status"] in STATUSES, f"choose a supported status for {key}")
        _require(result["basis"] in BASES, f"choose a supported evidence basis for {key}")
        _text(result["evidence"], key + ".evidence", 500)
        if result["status"] != "not_tested" or result["basis"] != "unknown":
            _require(result["evidence"].lower() not in ("unknown", "not tested", "not_tested")
                     and len(result["evidence"]) >= 12, f"describe concrete reviewed evidence for {key}")
        if result["status"] in ("works", "intermittent", "fails"):
            _require(result["basis"] == "observation", f"record an actual observation for {key}")
        elif result["status"] == "unsupported":
            _require(result["basis"] == "documentation", f"cite affirmative documentation for unsupported {key}")
        claimed |= result["status"] != "not_tested"
    _require(not require_result or claimed, "record at least one result before contributing; a draft is not evidence")
    return report


def _unique_fields(items):
    values = dict(items)
    _require(len(values) == len(items), "duplicate JSON field")
    return values


def load(path, *, require_result=False):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    _require(len(raw) <= MAX_BYTES, "system report exceeds 32 KiB")
    return validate(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields), require_result=require_result)


def write_draft(path, version):
    """Create a new private file and return its draft; never overwrite a report."""
    report = validate(draft(version))
    with open(path, "x", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    return report
