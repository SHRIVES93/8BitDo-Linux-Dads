"""Read one linked device's current version. Never fetch or apply firmware."""
import json
import re
import shutil
import subprocess
import uuid

from . import bluetooth, usb


def _usb_snapshot(binding):
    # fwupd's public GUIDs describe a product, not a port. Require a unique
    # physical match and an unchanged USB enumeration around the query.
    try:
        matches = [node for node in usb.USB.iterdir() if usb.PORT.fullmatch(node.name)
                   and usb.device_id(node) == binding["id"]]
    except OSError:
        return "unavailable", None
    if not any(node.name == binding["port"] for node in matches):
        return "disconnected", None
    if len(matches) > 1:
        return "ambiguous", None
    number = usb._read(matches[0] / "devnum")
    return ("ready", number) if re.fullmatch(r"[0-9]{1,3}", number) else ("unavailable", None)


def _devices():
    # No download, refresh, authentication, interaction or optional reporting.
    binary = shutil.which("fwupdmgr", path="/usr/bin:/usr/sbin:/bin:/sbin")
    if not binary:
        return []
    try:
        result = subprocess.run(
            [binary, "get-devices", "--json", "--show-all", "--no-authenticate",
             "--no-metadata-check", "--no-remote-check", "--no-unreported-check"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=6, check=True,
        )
        data = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        return []
    return data["Devices"] if isinstance(data, dict) and isinstance(data.get("Devices"), list) else []


def _version(identity, devices):
    vid, pid = identity.upper().split(":")
    instance = f"USB\\VID_{vid}&PID_{pid}"
    guid = str(uuid.uuid5(uuid.NAMESPACE_DNS, instance))

    def has(item, field, value):
        return isinstance(item.get(field), list) and value in item[field]

    matches = [item for item in devices if isinstance(item, dict)
               and (has(item, "Guid", guid) or has(item, "InstanceIds", instance))]
    if len(matches) != 1:
        return None
    device = matches[0]
    flags = device.get("Flags")
    if (device.get("Plugin") != "ebitdo" or not (
            has(device, "Protocols", "com.8bitdo") or device.get("Protocol") == "com.8bitdo")
            or not isinstance(flags, list)
            or any(flag in flags for flag in ("is-bootloader", "emulated", "historical", "unreachable"))):
        return None
    # Only the plugin's running firmware Version, never a candidate release,
    # bootloader version, input driver version or bcdDevice USB revision.
    version = device.get("Version")
    if (isinstance(version, str) and re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,8}){1,3}", version)
            and version.strip("0.")):
        return version
    return None


def check(binding):
    """The USB reading belongs only to the USB endpoint, even for a paired pad."""
    status, version, source = "unavailable", None, None
    if binding is None:
        status = "unlinked"
    elif binding["kind"] == "bluetooth":
        version = bluetooth.firmware_revision(binding)
        if version:
            status, source = "reported", "bluetooth"
    else:
        status, number = _usb_snapshot(binding)
        if status == "ready":
            version = _version(binding["id"], _devices())
            if _usb_snapshot(binding) != ("ready", number):
                status, version = "changed", None
            elif version:
                status, source = "reported", "fwupd"
            else:
                status = "unavailable"
    return {"status": status, "version": version, "source": source}
