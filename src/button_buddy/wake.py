"""Review USB wake settings, then authorize one bounded system transaction."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess

from . import usb, wake_helper as helper


RULES = helper.RULES
RUNTIME = helper.RUNTIME
SYSTEM_PATH = helper.SYSTEM_PATH
PACKAGED_HELPER = Path("/usr/libexec/button-buddy-wake-helper")
LOCAL_HELPER = Path("/usr/local/libexec/button-buddy-wake-helper")
SOURCE_HELPER = Path(__file__).with_name("wake_helper.py")
NO_SWITCH = "Linux does not expose a readable on/off USB wake switch for this device."


def shared_root(device):
    """Read only this direct receiver connection and its own shared policy."""
    parents = device["parents"]
    if device["id"] not in helper._SHARED_PRODUCTS or not parents or parents[0].get("kind") != "root":
        return None
    root = parents[0]
    if root.get("id") != helper._ROOT_ID or root.get("wakeup") not in helper.STATES:
        return None
    hub = root["port"]
    key = helper._root_key(hub)
    if not key or not helper._direct_receiver(device["port"], hub, device["id"]):
        return None
    # A recognized shared rule always persists. A live flag alone proves no ownership.
    managed = helper._shared_original(key) is not None
    if helper._root_key(hub) != key or helper.current(hub, helper._ROOT_ID) != root["wakeup"]:
        raise RuntimeError("Shared hub wake changed. Check the USB connection again.")
    return {"key": key, "hub": hub, "state": root["wakeup"], "managed": managed}


def status(device):
    """Read-only metadata for both the Home wizard and the device page."""
    result = {"state": device["wakeup"], "saved_state": None, "persistent": False,
              "managed": False, "manageable": device["wakeup"] in helper.STATES,
              "reason": "", "parents": [], "include_parents": False, "managed_identity": None}
    if not result["manageable"]:
        result["reason"] = NO_SWITCH
    if device.get("kind") == "hub":
        result.update(manageable=False, reason="Select the controller instead; external hubs can be included in its wake path.")
    try:
        records = helper.records()
        owned = [record for record in records if record.nodes[0].port == device["port"]]
        pending = helper.read_journal(device["port"])
        result["managed"] = bool(owned or pending)
        result["managed_identity"] = (pending["request"]["identity"] if pending else
                                      owned[0].nodes[0].identity if owned else None)
        foreign = [port for port in helper.pending_ports() if port != device["port"]]
        if foreign:
            raise ValueError(f"An interrupted USB wake change at {foreign[0]} needs recovery. Restore that device first.")
        if pending:
            raise ValueError("An interrupted USB wake change needs recovery. Restore original settings before trying again.")
        if len(owned) > 1:
            raise ValueError("Both temporary and persistent wake records exist; restore them before continuing.")
        if owned:
            node = owned[0].nodes[0]
            result.update(managed=True, saved_state=node.desired,
                          persistent=owned[0].path.parent == helper.RULES,
                          include_parents=len(owned[0].nodes) > 1)
            if node.identity != device["id"]:
                raise ValueError("The saved policy belongs to a different device on this port. Restore it before changing wake.")
        for parent in device["parents"]:
            owners = sorted({record.nodes[0].port for record in records for node in record.nodes
                             if node.port == parent["port"] and node.identity == parent["id"]
                             and record.nodes[0].port != device["port"]})
            result["parents"].append(dict(parent, managed_by=owners,
                                          editable=parent["kind"] == "hub" and parent["wakeup"] in helper.STATES))
    except (OSError, ValueError) as exc:
        result.update(manageable=False, reason=str(exc))
        result["parents"] = [dict(parent, managed_by=[], editable=False) for parent in device["parents"]]
    return result


def _trusted_path(path, missing=False):
    """Every existing component must be root-owned and not writable by others."""
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            if missing:
                continue
            raise RuntimeError(f"The system wake helper is missing: {path}") from None
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise RuntimeError(f"Refusing an unsafe system wake helper path: {item}")
        if item != path and not stat.S_ISDIR(info.st_mode):
            raise RuntimeError(f"The wake helper's parent is not a directory: {item}")
        if item == path and not stat.S_ISREG(info.st_mode):
            raise RuntimeError(f"The wake helper is not a regular file: {item}")


def _binary(name):
    path = shutil.which(name, path=SYSTEM_PATH)
    if not path:
        raise RuntimeError(f"Missing {name}. Install the USB prerequisites in System checks, then retry.")
    return path


def _authorize(argv, graphical, data=None):
    if os.geteuid() == 0:
        raise RuntimeError("Run PudgyPad as your regular desktop user; it asks for administrator approval when needed.")
    if graphical:
        command = [_binary("pkexec"), "--disable-internal-agent", *argv]
    else:
        command = [_binary("sudo"), "--", *argv]
    # A password prompt may legitimately take longer than a UI subprocess query.
    # Do not time out the caller and leave a privileged transaction running.
    result = subprocess.run(command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        if graphical and result.returncode == 126:
            raise RuntimeError("Administrator approval was cancelled. USB wake was not changed.")
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(detail or "Administrator approval failed. Check the desktop authentication agent and retry.")
    return result.stdout.decode("utf-8", errors="replace").strip()


def _installed_helper(graphical):
    source = SOURCE_HELPER.read_bytes()
    digest = hashlib.sha256(source).digest()
    updating = False
    for candidate in (PACKAGED_HELPER, LOCAL_HELPER):
        if not os.path.lexists(candidate):
            continue
        _trusted_path(candidate)
        if hashlib.sha256(candidate.read_bytes()).digest() == digest:
            return candidate
        if candidate == LOCAL_HELPER:
            receipt = LOCAL_HELPER.with_suffix(".sha256")
            try:
                _trusted_path(receipt)
                if helper.receipt_digest(receipt) != hashlib.sha256(candidate.read_bytes()).hexdigest():
                    raise ValueError("Installed helper differs from its managed receipt.")
            except (OSError, ValueError, RuntimeError) as exc:
                raise RuntimeError("The locally installed wake helper differs from this release and its managed receipt. "
                                   "Ask the administrator to review it before changing USB wake.") from exc
            updating = True
    _trusted_path(LOCAL_HELPER, missing=True)
    action = "Updating" if updating else "Installing"
    print(f"{action} the USB wake helper. Your desktop may ask for administrator approval again to apply this choice.")
    _authorize([_binary("install"), "-D", "-o", "root", "-g", "root", "-m", "0755", "--",
                str(SOURCE_HELPER), str(LOCAL_HELPER)], graphical)
    _trusted_path(LOCAL_HELPER)
    if hashlib.sha256(LOCAL_HELPER.read_bytes()).digest() != digest:
        raise RuntimeError("The installed wake helper does not match this release. No USB wake change was requested.")
    return LOCAL_HELPER


def _request(args):
    port = args.port
    helper.paths(port)
    if args.undo:
        if args.parents or args.persist or args.state:
            raise ValueError("Use --undo alone, optionally with --apply and --graphical.")
        pending = helper.read_journal(port)
        saved = [record for record in helper.records() if record.nodes[0].port == port]
        identity = (pending["request"]["identity"] if pending else
                    saved[0].nodes[0].identity if saved else "0000:0000")
        if args.identity and args.identity != identity:
            raise RuntimeError("The saved policy changed identity. Refresh the device list before restoring it.")
        topology = []
    else:
        device = usb.selected(port, all_devices=True)
        identity = device["id"]
        if args.identity and identity != args.identity:
            raise RuntimeError("The selected device changed. Refresh the device list before applying.")
        topology = [[parent["port"], parent["id"]] for parent in device["parents"]
                    if parent["kind"] == "hub" and parent["wakeup"] in helper.STATES]
    return {"protocol": 1, "action": "undo" if args.undo else "set", "port": port,
            "identity": identity, "state": args.state or "enabled", "persistent": args.persist,
            "parents": args.parents, "replace": bool(args.state), "topology": topology}


def _wake(args):
    request = _request(args)
    reviewed = helper.plan(request)
    print(helper.describe(reviewed))
    if not args.apply:
        print("Preview only. Add --apply to make these changes.")
        return 0
    if request["action"] == "undo" and not reviewed["old"]:
        return 0
    installed = _installed_helper(args.graphical)
    result = _authorize([_binary("python3"), "-I", "-S", str(installed)], args.graphical,
                        json.dumps(request, sort_keys=True).encode("ascii"))
    print(result)
    return 0


def register(subparsers):
    wake = subparsers.add_parser("wake", help="Preview, set or restore one device's USB wake policy")
    wake.add_argument("port", metavar="PORT", help="USB port from devices, such as 1-8.1")
    wake.add_argument("--state", choices=helper.STATES, help="Set wake on/off and update an existing managed policy")
    wake.add_argument("--id", dest="identity", help="Require the selected vendor:product ID before applying")
    wake.add_argument("--parents", action="store_true", help="Include capable external USB hubs when enabling wake")
    wake.add_argument("--persist", action="store_true", help="Remember the choice with port-specific udev rules")
    wake.add_argument("--undo", action="store_true", help="Restore original settings and remove the managed policy")
    wake.add_argument("--apply", action="store_true", help="Apply the displayed plan with administrator authorization")
    wake.add_argument("--graphical", action="store_true", help="Use the desktop authentication dialog instead of sudo")
    wake.set_defaults(handler=_wake)
