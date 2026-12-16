#!/usr/bin/python3 -IS
"""Bounded USB wake transactions. This helper imports no application code.

The privileged entry point accepts one versioned JSON request on stdin. Paths,
udev text, device ancestry and rollback records are derived here, never accepted
from the caller. Authentication is supplied by pkexec or sudo, not this module.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import NamedTuple


USB = Path("/sys/bus/usb/devices")
RULES = Path("/etc/udev/rules.d")
RUNTIME = Path("/run")
PORT = re.compile(r"[0-9]+-[0-9]+(?:\.[0-9]+)*")
USB_ID = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}")
STATES = ("enabled", "disabled")
MARKER = "# 8bitdo-linux wake v2"
LEGACY = "# 8bitdo-linux wake v1"
SYSTEM_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
LOCAL_HELPER = Path("/usr/local/libexec/button-buddy-wake-helper")
RECEIPT = LOCAL_HELPER.with_suffix(".sha256")
RECEIPT_HEADER = "# button-buddy-wake-helper sha256 v1\n"


class Node(NamedTuple):
    port: str
    identity: str
    original: str
    desired: str = "enabled"


class Record(NamedTuple):
    path: Path
    nodes: tuple
    data: bytes


def paths(port):
    if not isinstance(port, str) or not PORT.fullmatch(port):
        raise ValueError("Select a complete USB port from the device list.")
    return (RUNTIME / f"8bitdo-linux-{port}.wake",
            RULES / f"91-8bitdo-linux-{port}.rules")


def encode(port, nodes, persistent, legacy=False):
    if not nodes or nodes[0].port != port:
        raise ValueError("Unexpected device in the saved wake policy.")
    if legacy and not (nodes[0].identity.startswith("2dc8:") or nodes[0].identity == "28de:1304"):
        raise ValueError("Unexpected device in the legacy wake policy.")
    lines = [LEGACY if legacy else MARKER]
    for index, node in enumerate(nodes):
        if (not PORT.fullmatch(node.port) or not USB_ID.fullmatch(node.identity)
                or node.original not in STATES or node.desired not in STATES
                or (index and not nodes[index - 1].port.startswith(node.port + "."))):
            raise ValueError("Invalid USB path, identity or wake state in saved policy.")
        suffix = "" if legacy else " " + node.desired
        lines.append(f"# node {node.port} {node.identity} {node.original}{suffix}")
    if persistent:
        for node in nodes:
            vendor, product = node.identity.split(":")
            opposite = "disabled" if node.desired == "enabled" else "enabled"
            lines.append(
                'ACTION=="add", SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", '
                f'KERNEL=="{node.port}", ATTR{{idVendor}}=="{vendor}", '
                f'ATTR{{idProduct}}=="{product}", ATTR{{power/wakeup}}=="{opposite}", '
                f'ATTR{{power/wakeup}}="{node.desired}"'
            )
    return ("\n".join(lines) + "\n").encode("ascii")


def _read_owned(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError(f"Refusing an unsafe wake file: {path}")
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError(f"Wake file is too large: {path}")
    return data


def read_record(port, path):
    return parse_record(port, path, _read_owned(path))


def parse_record(port, path, data):
    try:
        lines = data.decode("ascii").splitlines()
        legacy = bool(lines and lines[0] == LEGACY)
        nodes = tuple(Node(*line[7:].split()) for line in lines if line.startswith("# node "))
        expected = encode(port, nodes, path.parent == RULES, legacy)
    except (TypeError, UnicodeError) as exc:
        raise ValueError(f"Invalid wake file: {path}") from exc
    if data != expected:
        raise ValueError(f"Refusing a modified wake file: {path}")
    return Record(path, nodes, data)


def records():
    result = []
    for folder, prefix, suffix in ((RUNTIME, "8bitdo-linux-", ".wake"),
                                   (RULES, "91-8bitdo-linux-", ".rules")):
        for path in sorted(folder.glob(prefix + "*" + suffix)):
            owner = path.name[len(prefix):-len(suffix)]
            if PORT.fullmatch(owner):
                result.append(read_record(owner, path))
    return result


def read(path):
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""


def identity(port):
    path = USB / port
    return (read(path / "idVendor") + ":" + read(path / "idProduct")).lower()


def state(port):
    return read(USB / port / "power/wakeup")


def current(port, expected):
    if identity(port) != expected:
        raise RuntimeError(f"USB device at {port} changed or was unplugged. Refresh the device list.")
    value = state(port)
    if value not in STATES:
        raise ValueError(f"No usable USB wake switch on {port}.")
    return value


def parent_nodes(port):
    for parent in (USB / port).resolve(strict=True).parents:
        if PORT.fullmatch(parent.name) and read(parent / "bDeviceClass") == "09":
            value = state(parent.name)
            device_id = identity(parent.name)
            if value in STATES and USB_ID.fullmatch(device_id):
                yield Node(parent.name, device_id, value)
        elif re.fullmatch(r"usb[0-9]+", parent.name):
            break  # Device policies never include the separate shared root setting.


def validate(request):
    allowed = {"protocol", "action", "port", "identity", "state", "persistent", "parents", "replace", "topology"}
    if (not isinstance(request, dict) or set(request) != allowed
            or type(request["protocol"]) is not int or request["protocol"] != 1):
        raise ValueError("Unrecognized wake request. Update PudgyPad and its wake helper together.")
    paths(request["port"])
    if request["action"] not in ("set", "undo") or request["state"] not in STATES:
        raise ValueError("Invalid wake action or target state.")
    if not isinstance(request["identity"], str) or not USB_ID.fullmatch(request["identity"]):
        raise ValueError("Select a device with a valid USB identity.")
    if any(type(request[key]) is not bool for key in ("persistent", "parents", "replace")):
        raise ValueError("Invalid wake options.")
    if request["state"] == "disabled" and request["parents"]:
        raise ValueError("Turning wake off does not disable other devices' USB hubs.")
    topology = request["topology"]
    if not isinstance(topology, list) or len(topology) > 32:
        raise ValueError("Invalid expected USB topology.")
    for item in topology:
        if (not isinstance(item, list) or len(item) != 2
                or not all(isinstance(value, str) for value in item)
                or not PORT.fullmatch(item[0]) or not USB_ID.fullmatch(item[1])
                or not request["port"].startswith(item[0] + ".")):
            raise ValueError("Invalid expected USB topology.")
    return request


def _claim(node, other_records):
    claims = [item for record in other_records for item in record.nodes
              if item.port == node.port and item.identity == node.identity]
    if any(item.desired == "disabled" for item in claims):
        raise ValueError(f"Another saved policy disables shared USB port {node.port}. Review that device first.")
    return claims


def plan(request):
    validate(request)
    port = request["port"]
    foreign = [owner for owner in pending_ports() if owner != port]
    if foreign:
        raise ValueError(f"An interrupted USB wake change at {foreign[0]} needs recovery. Restore that device first.")
    pending = read_journal(port)
    if pending:
        if request["identity"] != pending["request"]["identity"]:
            raise ValueError("The interrupted wake change belongs to a different device. Refresh before restoring it.")
        if request["action"] != "undo":
            raise ValueError("An interrupted wake change needs recovery. Restore original settings before trying again.")
        return {"request": request, "recovery": pending, "old": True, "nodes": (), "changes": []}
    all_records = records()
    own = [record for record in all_records if record.nodes[0].port == port]
    if len(own) > 1 and request["action"] != "undo":
        raise ValueError(f"Both temporary and persistent policies exist for {port}. Restore original settings first.")
    old = own[0] if own else None
    others = [record for record in all_records if record not in own]
    if request["action"] == "undo":
        if any(record.nodes[0].identity != request["identity"] for record in own):
            raise ValueError("The saved wake policy changed identity. Refresh before restoring it.")
        originals = {}
        for record in own:
            for node in record.nodes:
                key = (node.port, node.identity)
                if key in originals and originals[key] != node.original:
                    raise ValueError("Saved wake policies disagree about original states; administrator review is needed.")
                originals[key] = node.original
        nodes = ()
    else:
        live = current(port, request["identity"])
        if read(USB / port / "bDeviceClass") == "09":
            raise ValueError("Select the controller instead; external hubs are managed only as part of its wake path.")
        if old and old.nodes[0].identity != request["identity"]:
            raise ValueError("Saved wake settings belong to a different device. Restore those settings first.")
        if old and not request["replace"]:
            raise ValueError(f"Settings exist. Use --state to update them, or wake {port} --undo to restore them.")
        original = old.nodes[0].original if old else live
        nodes = [Node(port, request["identity"], original, request["state"])]
        if request["parents"]:
            parents = list(parent_nodes(port))
            if [[node.port, node.identity] for node in parents] != request["topology"]:
                raise RuntimeError("The USB hub path changed. Refresh the device list before applying.")
            for node in parents:
                previous = [item for item in old.nodes if item.port == node.port and item.identity == node.identity] if old else []
                owners = _claim(node, others)
                originals = {item.original for item in [*previous, *owners]}
                if len(originals) > 1:
                    raise ValueError(f"Saved policies disagree about original wake on shared hub {node.port}.")
                nodes.append(node._replace(original=next(iter(originals), node.original)))
        # A directly selected hub may also be held by a receiver's saved plan.
        claims = _claim(nodes[0], others)
        if claims and nodes[0].desired == "disabled":
            raise ValueError(f"Another controller still needs shared USB hub {port}. Turn off that controller's wake first.")
        nodes = tuple(nodes)
    changes = [(node, node.desired) for node in nodes]
    retained = {(node.port, node.identity) for node in nodes}
    for saved in own:
        for node in reversed(saved.nodes):
            if (node.port, node.identity) in retained:
                continue
            retained.add((node.port, node.identity))
            claims = _claim(node, others)
            target = "enabled" if claims else node.original
            if identity(node.port) == node.identity:
                changes.append((node, target))
    target_path = paths(port)[int(request["persistent"])] if nodes else None
    return {"request": request, "old": old, "olds": own, "records": all_records,
            "nodes": nodes, "changes": changes, "path": target_path}


def describe(reviewed):
    request, old = reviewed["request"], reviewed["old"]
    if reviewed.get("recovery"):
        return "Recover the interrupted USB wake change, then restore the original settings. Other saved device policies are preserved."
    if request["action"] == "undo" and not old:
        return f"No managed wake settings for {request['port']}."
    lines = []
    for node, target in reviewed["changes"]:
        action = "Restore" if node not in reviewed["nodes"] else "Set"
        lines.append(f"{action} {node.port} ({node.identity}) USB wake to {target}.")
    if reviewed["nodes"]:
        lines.append("Remember this choice for this USB port after restart." if request["persistent"]
                     else "Temporary choice; disconnecting or restarting may reset it.")
    if any(node.port != request["port"] for node, _ in reviewed["changes"]):
        lines.append("Hub wake also affects other devices on those hubs; active shared policies are preserved.")
    lines.append("Root hubs, host-controller and firmware settings are unchanged.")
    return "\n".join(lines)


def _atomic_write(path, data):
    fd, name = tempfile.mkstemp(prefix=".button-buddy-wake-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), 0o644)
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _set(node, target, *, root_key=None):
    before = current(node.port, node.identity)
    if before == target:
        return
    fd = os.open(USB / node.port / "power/wakeup", os.O_WRONLY | os.O_NOFOLLOW)
    try:
        # Recheck after opening: a disappeared sysfs object must never be treated
        # as confirmation that a new device at the same port was changed.
        current(node.port, node.identity)
        if root_key is not None and _root_key(node.port) != root_key:
            raise RuntimeError("The shared USB hub changed. Refresh and review it again.")
        os.write(fd, (target + "\n").encode("ascii"))
    finally:
        os.close(fd)
    if current(node.port, node.identity) != target:
        raise RuntimeError(f"Could not confirm USB wake on {node.port}.")


def _reload():
    command = shutil.which("udevadm", path=SYSTEM_PATH)
    if not command:
        raise RuntimeError("udevadm is missing. Install the USB prerequisites and retry.")
    subprocess.run([command, "control", "--reload"], check=True,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, timeout=30)


def _unchanged(reviewed):
    if records() != reviewed["records"]:
        raise RuntimeError("Saved USB wake settings changed. Refresh and retry.")


def journal_path(port):
    paths(port)
    return RUNTIME / f"8bitdo-linux-{port}.wake-pending"


def pending_ports():
    result = []
    prefix, suffix = "8bitdo-linux-", ".wake-pending"
    for path in sorted(RUNTIME.glob(prefix + "*" + suffix)):
        port = path.name[len(prefix):-len(suffix)]
        if PORT.fullmatch(port) and read_journal(port):
            result.append(port)
    return result


def read_journal(port):
    path = journal_path(port)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe USB wake recovery journal.")
        data = stream.read(262145)
    try:
        if len(data) > 262144:
            raise ValueError("Oversize journal")
        value = json.loads(data)
        if (not isinstance(value, dict) or set(value) != {"request", "olds", "nodes", "before"}
                or validate(value["request"])["port"] != port):
            raise ValueError("Unexpected journal fields")
        if not isinstance(value["olds"], list) or len(value["olds"]) > 2:
            raise ValueError("Unexpected old records")
        old_records = []
        for record in value["olds"]:
            if (not isinstance(record, dict) or set(record) != {"persistent", "data"}
                    or type(record["persistent"]) is not bool or not isinstance(record["data"], str)):
                raise ValueError("Invalid old record")
            old_records.append(parse_record(port, paths(port)[int(record["persistent"])], record["data"].encode("ascii")))
        if len({record.path for record in old_records}) != len(old_records):
            raise ValueError("Duplicate old record")
        for key in ("nodes", "before"):
            if not isinstance(value[key], list) or len(value[key]) > 64:
                raise ValueError("Invalid recovery nodes")
        nodes = tuple(Node(*node) for node in value["nodes"])
        if nodes:
            encode(port, nodes, value["request"]["persistent"])
        before = []
        for row in value["before"]:
            node, live = Node(*row[:4]), row[4]
            if len(row) != 5 or live not in STATES:
                raise ValueError("Invalid original state")
            if not (node.port == port or port.startswith(node.port + ".")):
                raise ValueError("Unrelated recovery device")
            encode(node.port, (node,), False)
            before.append((node, live))
        if (not before and not old_records and not nodes) or len({node.port for node, _ in before}) != len(before):
            raise ValueError("Empty or duplicate recovery state")
    except (TypeError, IndexError, UnicodeError, ValueError) as exc:
        raise ValueError("Refusing a modified USB wake recovery journal.") from exc
    return {"request": value["request"], "olds": old_records, "nodes": nodes, "before": before}


def _write_journal(reviewed, before):
    request = reviewed["request"]
    data = {"request": request,
            "olds": [{"persistent": record.path.parent == RULES, "data": record.data.decode("ascii")}
                     for record in reviewed["olds"]],
            "nodes": [list(node) for node in reviewed["nodes"]],
            "before": [[*node, live] for node, live in before]}
    _atomic_write(journal_path(request["port"]), json.dumps(data, sort_keys=True).encode("ascii"))


def _recover(pending):
    request, olds, nodes = pending["request"], pending["olds"], pending["nodes"]
    port = request["port"]
    target = paths(port)[int(request["persistent"])] if nodes else None
    expected = [(record.path, record.data) for record in olds]
    if target:
        expected.append((target, encode(port, nodes, request["persistent"])))
    for record in records():
        if record.nodes[0].port == port and (record.path, record.data) not in expected:
            raise ValueError("A wake policy changed after interruption; administrator review is needed.")
    failures = []
    for node, live in reversed(pending["before"]):
        if identity(node.port) != node.identity:
            continue
        try:
            _set(node, live)
        except (OSError, ValueError, RuntimeError) as exc:
            failures.append(str(exc))
    if failures:
        raise RuntimeError("USB wake recovery is incomplete: " + "; ".join(failures))
    for record in olds:
        _atomic_write(record.path, record.data)
    if target and all(record.path != target for record in olds):
        target.unlink(missing_ok=True)
    if request["persistent"] or any(record.path.parent == RULES for record in olds):
        _reload()
    journal_path(port).unlink()


def receipt_digest(path):
    """Read a managed-install receipt; it never grants administrator access."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe USB wake helper installation receipt.")
        data = stream.read(256)
    try:
        value = data.decode("ascii")
    except UnicodeError as exc:
        raise ValueError("Modified USB wake helper installation receipt.") from exc
    digest = value[len(RECEIPT_HEADER):-1]
    if value != RECEIPT_HEADER + digest + "\n" or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Modified USB wake helper installation receipt.")
    return digest


def _record_install():
    # A native package owns its helper. A copied home/AppImage helper records
    # its exact bytes so later releases can replace an unmodified managed copy.
    # This runs only in the authorized entry point, never on a module import.
    if os.geteuid() != 0 or Path(__file__) != LOCAL_HELPER:
        return
    for path in (*reversed(LOCAL_HELPER.parents), LOCAL_HELPER):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe local USB wake helper installation.")
    if os.path.lexists(RECEIPT):
        receipt_digest(RECEIPT)
    digest = hashlib.sha256(LOCAL_HELPER.read_bytes()).hexdigest()
    _atomic_write(RECEIPT, (RECEIPT_HEADER + digest + "\n").encode("ascii"))


# A bus number is transient. Match the USB 2 root of one PCI xHCI controller
# both here and at boot. Never treat a device or external hub as a root.
_ROOT_ID = "1d6b:0002"
# IDs can also identify unrelated pads, notably 3106 on Ultimate 2.4G.
# Require an exact product match. Never authorize a generic emulation ID or
# the adapter's unpaired 3107 "IDLE" identity from the controller label.
_ADAPTER_PRODUCTS = {
    "2dc8:3100": ("8bitdo receiver", "8bitdo adapter"),
    "2dc8:3105": ("8bitdo receiver", "8bitdo adapter 2"),
    "2dc8:3106": ("8bitdo receiver", "8bitdo wireless adapter"),
}
_SHARED_PRODUCTS = {
    "2dc8:3109": ("8bitdo pro 3 receiver",),
    "2dc8:310b": ("8bitdo pro 3 receiver",),
    **_ADAPTER_PRODUCTS,
}
_SHARED_ACTIONS = ("shared_enable", "shared_restore")


def _root_key(hub):
    if not re.fullmatch(r"usb[0-9]+", hub) or identity(hub) != _ROOT_ID:
        return None
    root = (USB / hub).resolve()
    host = root.parent
    if (root.name != hub or read(root / "bDeviceClass") != "09"
            or not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]", host.name)
            or read(host / "class") != "0x0c0330"):
        return None
    vendor, device = read(host / "vendor"), read(host / "device")
    if all(re.fullmatch(r"0x[0-9a-f]{4}", value) for value in (vendor, device)):
        return f"{host.name}-{vendor}-{device}"
    return None


def _shared_path(key):
    return RULES / f"91-pudgypad-usb2-{key}.rules"


def _shared_rule(key, original):
    address, vendor, device = key.split("-")
    return (
        f"# PudgyPad shared hub v1 original {original}\n"
        'ACTION=="add", SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", KERNEL=="usb[0-9]*", '
        f'SUBSYSTEMS=="pci", KERNELS=="{address}", ATTRS{{vendor}}=="{vendor}", '
        f'ATTRS{{device}}=="{device}", ATTRS{{class}}=="0x0c0330", '
        'ATTR{idVendor}=="1d6b", ATTR{idProduct}=="0002", ATTR{bDeviceClass}=="09", '
        'ATTR{power/wakeup}=="disabled", ATTR{power/wakeup}="enabled"\n'
    ).encode("ascii")


def _shared_original(key):
    # The rule is also the restore record. Never adopt a file by name alone.
    path = _shared_path(key)
    try:
        contents = _read_owned(path)
    except FileNotFoundError:
        return None
    for original in STATES:
        if contents == _shared_rule(key, original):
            return original
    raise ValueError(f"Refusing a modified shared hub rule: {path}")


def _direct_receiver(port, hub, expected=None):
    """Return the matched product only for a receiver directly under this root."""
    if not re.fullmatch(hub[3:] + r"-[0-9]+", port):
        return None
    path = USB / port
    actual = identity(port)
    if actual not in _SHARED_PRODUCTS or (expected is not None and expected != actual):
        return None
    product = read(path / "product").casefold()
    if (product not in _SHARED_PRODUCTS[actual] or path.resolve().parent != (USB / hub).resolve()
            or read(path / "bDeviceClass") in ("09", "e0")):
        return None
    return product


def shared_hubs(*, selected=None, problems=None):
    """One setting per host USB 2 root. A saved hub outlives its receiver."""
    result = []
    for root in sorted(USB.glob("usb[0-9]*")):
        hub = root.name
        key = _root_key(hub)
        if not key or (selected is not None and selected != key):
            continue
        try:
            original = _shared_original(key)
            if not original and state(hub) not in STATES:
                continue
            ports = sorted(p.name for p in USB.glob(hub[3:] + "-*") if _direct_receiver(p.name, hub))
            if not ports and not original:
                continue
            live = current(hub, _ROOT_ID)
            result.append({"key": key, "hub": hub, "state": live,
                           "original": original or live, "managed": bool(original), "ports": ports})
        except (OSError, ValueError, RuntimeError) as error:
            if problems is None:
                raise
            problems.append(f"Cannot check shared hub {hub}: {error}")
    return result


def shared_request(key, port="", identity=""):
    """Construct the complete review from hardware and the owned rule."""
    matches = shared_hubs(selected=key)
    if len(matches) != 1 or matches[0]["key"] != key:
        raise ValueError("The selected shared hub is unavailable or ambiguous. Refresh devices.")
    item = matches[0]
    restore = not port and not identity
    if restore:
        if not item["managed"]:
            raise ValueError("There is no saved shared hub setting to restore.")
    else:
        product = _direct_receiver(port, item["hub"], identity) if port in item["ports"] else None
        if not product:
            raise ValueError("Check the directly connected 8BitDo receiver and review its shared hub again.")
    request = {"protocol": 1, "action": "shared_restore" if restore else "shared_enable",
               "port": port, "identity": identity, "key": key, "hub": item["hub"],
               "original": item["original"], "state": item["state"], "managed": item["managed"]}
    if identity in _ADAPTER_PRODUCTS:
        # Bind the preview to this specific descriptor even if another
        # allowed product with the same ID appears during authorization.
        request["product"] = product
    return request


def shared_verified(request):
    enable = request["action"] == "shared_enable"
    hub, key = request["hub"], request["key"]
    return (_root_key(hub) == key
            and current(hub, _ROOT_ID) == ("enabled" if enable else request["original"])
            and _shared_original(key) == (request["original"] if enable else None))


def _validate_transaction(request):
    if not isinstance(request, dict) or request.get("action") not in _SHARED_ACTIONS:
        return validate(request)
    if (type(request.get("protocol")) is not int or type(request.get("managed")) is not bool
            or not all(isinstance(request.get(field), str) for field in ("key", "port", "identity"))
            or request != shared_request(request["key"], request["port"], request["identity"])):
        raise ValueError("The shared hub or its saved settings changed. Refresh and review again.")
    return request


def _transact_shared(request):
    # The caller has re-derived and compared the complete request under lock.
    key, original = request["key"], request["original"]
    path = _shared_path(key)
    enable = request["action"] == "shared_enable"
    node = Node(request["hub"], _ROOT_ID, request["state"])
    before = original if request["managed"] else None
    after = original if enable else None

    def save_rule(saved):
        stored = _shared_original(key)
        if stored not in (before, after):
            raise RuntimeError("The shared hub rule changed during the transaction.")
        if saved and not stored:
            _atomic_write(path, _shared_rule(key, saved))
        if not saved and stored:
            path.unlink()

    try:
        # Save before enabling. Keep the original until live restore succeeds.
        if enable:
            save_rule(after)
        if _root_key(node.port) != key:
            raise RuntimeError("The selected USB hub changed. Refresh and review again.")
        _set(node, "enabled" if enable else original, root_key=key)
        if not enable:
            save_rule(None)
        _reload()
        if not shared_verified(request):
            raise RuntimeError("Could not verify the shared hub and its saved rule.")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        # Revert persistence even if the kernel removed or renumbered the root.
        # Never write through a recycled bus number to another controller.
        failures = []
        try:
            save_rule(before)
            _reload()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            failures.append(str(exc))
        try:
            if _root_key(node.port) == key:
                _set(node, node.original, root_key=key)
        except (OSError, ValueError, RuntimeError) as exc:
            failures.append(f"Could not return {node.port} to {node.original}: {exc}")
        if failures:
            raise RuntimeError(f"{error}\nRecovery incomplete: {' '.join(failures)}") from error
        raise
    return "Shared hub wake enabled across reboots." if enable else f"Shared hub restored to {original}."


def transact(request):
    if os.geteuid() != 0:
        raise RuntimeError("The wake helper needs administrator authorization.")
    _validate_transaction(request)
    lock_path = RUNTIME / "8bitdo-linux-wake.lock"
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "rb+") as lock:
        info = os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe wake transaction lock.")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another USB wake change is running. Wait and try again.") from exc
        if request["action"] in _SHARED_ACTIONS:
            return _transact_shared(_validate_transaction(request))
        reviewed = plan(request)  # Re-read hardware and policy only after authorization.
        if reviewed.get("recovery"):
            _recover(reviewed["recovery"])
            reviewed = plan(request)
        old, path, nodes = reviewed["old"], reviewed["path"], reviewed["nodes"]
        if request["action"] == "undo" and not old:
            return describe(reviewed)
        before = [(node, current(node.port, node.identity)) for node, _ in reviewed["changes"]]
        data = encode(request["port"], nodes, request["persistent"]) if nodes else None
        _unchanged(reviewed)
        # Retain both metadata and live originals before replacing any policy.
        # Recovery survives cancellation, process death and a failed rollback.
        _write_journal(reviewed, before)
        reload_needed = request["persistent"] or any(record.path.parent == RULES for record in reviewed["olds"])
        try:
            if path:
                _atomic_write(path, data)
            for node, target in reviewed["changes"]:
                _set(node, target)
            for record in reviewed["olds"]:
                if record.path != path:
                    if read_record(request["port"], record.path) != record:
                        raise RuntimeError("Saved wake policy changed during the transaction.")
                    record.path.unlink()
            if reload_needed:
                _reload()
            journal_path(request["port"]).unlink(missing_ok=True)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
            pending = read_journal(request["port"])
            if pending:
                try:
                    _recover(pending)
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as recovery:
                    raise RuntimeError(f"{error}\nRecovery incomplete: {recovery}. Restore original settings to retry.") from error
            raise
        return describe(reviewed) + "\nUSB wake settings verified. Test physical wake from suspend separately."


def main():
    try:
        raw = sys.stdin.buffer.read(8193)
        if len(raw) > 8192:
            raise ValueError("Wake request is too large.")
        request = json.loads(raw)
        _validate_transaction(request)
        _record_install()
        summary = transact(request)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
