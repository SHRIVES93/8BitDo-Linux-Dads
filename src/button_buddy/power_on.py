"""Read public DMI identifiers and explain documented USB shutdown-wake support.

This module never changes firmware or Linux wake settings, queries a network,
reads unique machine identifiers, or performs a power action. DMI identifies
hardware; it does not prove its current settings or the selected receiver's
ability to power on a PC.
"""
from pathlib import Path
import re
import unicodedata

from .power_on_catalog import CATALOG, MSI


DMI_ROOT = Path("/sys/class/dmi/id")
FIELDS = ("sys_vendor", "product_name", "product_version", "board_vendor", "board_name",
          "board_version", "bios_vendor", "bios_version", "bios_date")
MAX_FIELD_BYTES = 256
PLACEHOLDERS = {
    "", "none", "unknown", "not specified", "not applicable", "n/a", "default string",
    "to be filled by o.e.m.", "to be filled by o.e.m", "to be filled by oem",
    "system manufacturer", "system product name", "system version", "base board product name",
    "base board manufacturer", "base board version", "invalid", "0", "00000000",
}
LIMITATIONS = (
    "BIOS settings have not been read or changed. The receiver and its USB path remain unverified.",
    "Linux USB wake being on, a receiver light, or a successful sleep test does not prove power-on after shutdown.",
    "Keep standby power available. An unplugged desktop, or one with its PSU switched off, cannot start through ordinary USB.",
)
BIOS_SCOPE = ("The manufacturer source does not specify a BIOS version range. "
              "This is model documentation, not verification of every BIOS release.")


def _key(value):
    return " ".join(value.split()).casefold() if value else ""


def _clean(value):
    if not isinstance(value, str) or len(value.encode("utf-8", errors="replace")) > MAX_FIELD_BYTES:
        return None
    value = value.strip()
    if any(unicodedata.category(char).startswith("C") for char in value) or _key(value) in PLACEHOLDERS:
        return None
    return value


def read_identity(root=None):
    """Read only bounded public product/firmware fields, with no privileged fallback."""
    root = DMI_ROOT if root is None else Path(root)
    identity = {}
    for field in FIELDS:
        try:
            with (root / field).open("rb") as stream:
                raw = stream.read(MAX_FIELD_BYTES + 1)
            value = raw.decode("utf-8") if len(raw) <= MAX_FIELD_BYTES else None
        except (OSError, UnicodeError):
            value = None
        identity[field] = _clean(value)
    return identity


def _matches(identity, match):
    vendor = "board_vendor" if match.field == "board_name" else "sys_vendor"
    model = _key(identity.get(match.field))
    if match.field == "board_name" and _key(identity.get(vendor)) in {_key(item) for item in MSI}:
        # MSI DMI appends a board code to the full retail model. Codes are
        # shared by variants: keep the complete model, never match the code.
        # Format evidence: LibreHardwareMonitor's Motherboard/Identification.cs.
        model = re.sub(r" \(ms-[0-9a-z]{4}\)$", "", model)
    return (_key(identity.get(vendor)) in {_key(item) for item in match.vendors}
            and model in {_key(item) for item in match.models})


def _in_scope(identity, profile):
    return ((not profile.bios_versions or identity["bios_version"] in profile.bios_versions)
            and (not profile.board_versions or identity["board_version"] in profile.board_versions))


def _virtual(identity):
    # These are explicit guest identifiers, not an inference from missing DMI.
    vendors = {"qemu", "vmware, inc.", "innotek gmbh", "xen", "parallels software international inc."}
    products = {"kvm", "virtualbox", "vmware virtual platform", "hvm domu", "parallels virtual platform"}
    return (_key(identity["sys_vendor"]) in vendors or _key(identity["product_name"]) in products
            or (_key(identity["sys_vendor"]) == "microsoft corporation"
                and _key(identity["product_name"]) == "virtual machine"))


def _sources(profiles):
    seen = set()
    result = []
    for profile in profiles:
        for source in profile.sources:
            if source.url not in seen:
                result.append({"title": source.title, "url": source.url, "reviewed": source.reviewed})
                seen.add(source.url)
    return result


def report(identity=None):
    """Return documentation evidence, keeping firmware settings and receiver unverified.

    An explicit empty identity is useful for callers that could not read DMI;
    unlike an omitted identity, it must never trigger another host probe.
    """
    identity = read_identity() if identity is None else {key: _clean(identity.get(key)) for key in FIELDS}
    result = {
        "schema": 1, "status": "unknown", "title": "Shutdown power-on is not yet verified",
        "summary": "No reviewed record matches this motherboard or PC model. That does not mean USB power-on is unavailable.",
        "identity": identity, "profile": None, "bios_scope": "No BIOS-specific evidence matches this system.",
        "settings": [], "limitations": list(LIMITATIONS), "sources": [],
        "firmware_settings": "not_checked", "receiver": "unverified",
    }
    if _virtual(identity):
        result["summary"] = ("This appears to be a virtual machine. Its reported model cannot establish "
                             "the physical PC's shutdown-wake support.")
        return result
    if not any(identity[field] for field in ("sys_vendor", "product_name", "board_vendor", "board_name")):
        result["summary"] = ("This system did not provide usable motherboard or PC model information. "
                             "Shutdown power-on is unverified; wake from sleep can still be set up.")
        return result
    candidates = [profile for profile in CATALOG if any(_matches(identity, match) for match in profile.matches)]
    applicable = [profile for profile in candidates if _in_scope(identity, profile)]
    result["sources"] = _sources(candidates)
    if candidates and not applicable:
        result["summary"] = ("The model has a reviewed record, but the detected BIOS or board revision "
                             "is outside its documented scope. Shutdown power-on remains unverified.")
        return result
    if len(applicable) > 1:
        result["summary"] = ("More than one reviewed record matches this system. Resolve the catalog "
                             "overlap before relying on its shutdown-wake assessment.")
        return result
    if not applicable:
        return result
    profile = applicable[0]
    result.update(status=profile.status, profile=profile.key, settings=list(profile.settings),
                  limitations=[*profile.limitations, *LIMITATIONS], sources=_sources((profile,)))
    if profile.bios_versions:
        result["bios_scope"] = "The detected BIOS version exactly matches this record's documented version scope."
    else:
        result["bios_scope"] = BIOS_SCOPE
    if profile.status == "documented":
        result["title"] = "Motherboard support documented"
        result["summary"] = ("The manufacturer documents USB power-on from shutdown (S5) for this model. "
                             "Review its BIOS steps, then test your receiver separately.")
    else:
        result["title"] = "Manufacturer documents no USB power-on from shutdown"
        result["summary"] = ("The manufacturer lists this model as unable to power on from shutdown (S5) "
                             "using USB. Wake from sleep is a separate capability.")
    return result


def describe(data, *, include_sources=True):
    """Share one plain-text explanation with CLI, diagnostics and optional clients."""
    identity = data["identity"]
    board = " ".join(filter(None, (identity.get("board_vendor"), identity.get("board_name"))))
    system = " ".join(filter(None, (identity.get("sys_vendor"), identity.get("product_name"))))
    lines = ["Power on after shutdown: " + data["title"],
             "Motherboard: " + (board or "Unavailable"),
             "PC model: " + (system or "Unavailable"),
             "Board revision: " + (identity.get("board_version") or "Unavailable"),
             "BIOS: " + (identity.get("bios_version") or "Unavailable")
             + " | Date: " + (identity.get("bios_date") or "Unavailable"),
             data["summary"], data["bios_scope"],
             "Current BIOS settings: not checked. Selected receiver: unverified."]
    lines.extend("- " + step for step in data["settings"])
    lines.extend("- " + note for note in data["limitations"])
    if include_sources:
        lines.extend(source["title"] + ": " + source["url"] for source in data["sources"])
    return "\n".join(lines)
