"""Opt-in USB wake policy for one receiver and explicitly selected hubs."""
from pathlib import Path
import stat
from typing import NamedTuple

from . import usb


RULES = Path("/etc/udev/rules.d")
RUNTIME = Path("/run")
MARKER = "# 8bitdo-linux wake v1"


class Node(NamedTuple):
    port: str
    identity: str
    original: str

    @property
    def path(self):
        return usb.USB / self.port


def _paths(port):
    if not usb.PORT.fullmatch(port):
        raise ValueError("Use a USB port from '8bitdo-linux devices', for example 1-11.4.")
    return (RUNTIME / f"8bitdo-linux-{port}.wake",
            RULES / f"91-8bitdo-linux-{port}.rules")


def _encode(port, nodes, persistent):
    # All values are constrained before they become privileged paths or udev text.
    if not nodes or nodes[0].port != port or not (
            nodes[0].identity.startswith("2dc8:") or nodes[0].identity == "28de:1304"):
        raise ValueError("Unexpected USB receiver in wake settings.")
    lines = [MARKER]
    for index, node in enumerate(nodes):
        if (not usb.PORT.fullmatch(node.port) or not usb.USB_ID.fullmatch(node.identity)
                or node.original not in ("enabled", "disabled")
                or (index and not nodes[index - 1].port.startswith(node.port + "."))):
            raise ValueError("Invalid USB path, ID or wake state.")
        lines.append(f"# node {node.port} {node.identity} {node.original}")
    if persistent:
        for node in nodes:
            vendor, product = node.identity.split(":")
            lines.append(
                'ACTION=="add", SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", '
                f'KERNEL=="{node.port}", ATTR{{idVendor}}=="{vendor}", '
                f'ATTR{{idProduct}}=="{product}", ATTR{{power/wakeup}}=="disabled", '
                'ATTR{power/wakeup}="enabled"'
            )
    return ("\n".join(lines) + "\n").encode("ascii")


def _load(port, path):
    # Require the entire root-owned file to match our format before removing it.
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError(f"Refusing to manage an unsafe wake file: {path}")
    data = path.read_bytes()
    nodes = []
    for line in data.decode("ascii").splitlines():
        if line.startswith("# node "):
            port_id, identity, original = line[7:].split()
            nodes.append(Node(port_id, identity, original))
    if data != _encode(port, nodes, path.parent == RULES):
        raise ValueError(f"Refusing to change a modified wake file: {path}")
    return nodes


def _plan(port, parents):
    device = usb.selected(port)
    print(f"Receiver {port} {device['id']}: {device['wakeup']}")
    if device["wakeup"] not in ("enabled", "disabled"):
        raise ValueError("No usable receiver wake flag. Changing a hub cannot add this capability.")
    nodes = [Node(port, device["id"], device["wakeup"])]
    for parent in device["parents"]:
        state = parent["wakeup"]
        include = parents and parent["kind"] == "hub" and state in ("enabled", "disabled")
        action = "include" if include else "observe only"
        print(f"  {parent['kind']} {parent['port']} {parent['id']}: {state} ({action})")
        if include:
            nodes.append(Node(parent["port"], parent["id"], state))
    if len(nodes) > 1:
        print("Hub wake policy also affects other devices on those hubs.")
        hubs = {node.port for node in nodes[1:]}
        # One owner per shared hub keeps a later --undo from disabling wake
        # behind another receiver's back.
        for folder, prefix, suffix in ((RUNTIME, "8bitdo-linux-", ".wake"),
                                       (RULES, "91-8bitdo-linux-", ".rules")):
            for record in folder.glob(prefix + "*" + suffix):
                owner = record.name[len(prefix):-len(suffix)]
                if not usb.PORT.fullmatch(owner) or not any(owner.startswith(p + ".") for p in hubs):
                    continue
                if any(n.port in hubs for n in _load(owner, record)[1:]):
                    raise ValueError(f"{owner} already manages a shared hub. Omit --parents.")
    return nodes


def _set(node, state):
    if usb.device_id(node.path) != node.identity:
        raise RuntimeError(f"USB device at {node.port} changed. Rescan before continuing.")
    current = usb.wake_state(node.path)
    if current == state:
        return
    if current not in ("enabled", "disabled"):
        raise RuntimeError(f"No usable wake flag on {node.port}.")
    # GNU dd's nocreat prevents attempts to create absent attributes.
    usb.admin("dd", f"of={node.path / 'power/wakeup'}", "conv=nocreat,notrunc",
              "oflag=nofollow", "status=none", data=(state + "\n").encode("ascii"))
    if usb.device_id(node.path) != node.identity or usb.wake_state(node.path) != state:
        raise RuntimeError(f"Could not confirm {node.port} wake setting.")


def _undo(port, path, apply):
    nodes = _load(port, path)
    print(f"Remove {path}")
    for node in reversed(nodes):
        # Skip unplugged hardware and devices now occupying an old port.
        if usb.device_id(node.path) != node.identity:
            print(f"  Skip {node.port}, original device absent or changed.")
        elif node.original == "disabled":
            print(f"  Restore {node.port} {node.identity} to disabled.")
            if apply:
                _set(node, "disabled")
    if apply:
        if _load(port, path) != nodes:
            raise RuntimeError(f"Wake settings changed during rollback. Inspect {path}.")
        usb.admin("rm", "--", str(path))
        if path.parent == RULES:
            usb.admin("udevadm", "control", "--reload")
        print("Wake settings removed.")
    else:
        print("Preview only. Add --apply to undo.")


def _wake(args):
    port = args.port
    temporary, permanent = _paths(port)
    existing = [p for p in (temporary, permanent) if p.exists() or p.is_symlink()]
    if args.undo:
        if args.parents or args.persist:
            raise ValueError("Use --undo alone or with --apply. The saved file identifies all targets.")
        if not existing:
            print(f"No managed wake settings for {port}.")
            return 0
        for path in existing:
            _undo(port, path, args.apply)
        return 0
    if existing:
        raise ValueError(f"Settings exist. Run 8bitdo-linux wake {port} --undo before replacing them.")

    nodes = _plan(port, args.parents)
    if not args.persist and all(n.original == "enabled" for n in nodes):
        print("All selected wake flags are already enabled.")
        return 0
    path = permanent if args.persist else temporary
    data = _encode(port, nodes, args.persist)
    print(f"Enable wake on the selected USB path. Save previous settings in {path}")
    if args.persist:
        print(data.decode("ascii"), end="")
    if not args.apply:
        print("Preview only. Add --apply to make these changes.")
        return 0

    # Keep rollback information even across a crash. Exclusive creation prevents
    # overwriting another policy or a pre-existing administrator's file.
    usb.admin("dd", f"of={path}", "conv=excl", "oflag=nofollow", "status=none", data=data)
    try:
        if stat.S_IMODE(path.lstat().st_mode) != 0o644:
            usb.admin("chmod", "0644", str(path))
        if _load(port, path) != nodes:
            raise RuntimeError(f"Could not verify {path}.")
        for node in nodes:
            _set(node, "enabled")
        if args.persist:
            usb.admin("udevadm", "control", "--reload")
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt):
        print(f"Setup interrupted. To retry cleanup: 8bitdo-linux wake {port} --undo --apply")
        _undo(port, path, True)
        raise
    print(f"Wake flags enabled. Undo with 8bitdo-linux wake {port} --undo --apply")
    return 0


def register(subparsers):
    wake = subparsers.add_parser("wake", help="Preview, enable or restore a USB wake path")
    wake.add_argument("port", metavar="PORT", help="Receiver port from devices, such as 1-8.1")
    wake.add_argument("--parents", action="store_true", help="Include capable external USB hubs")
    wake.add_argument("--persist", action="store_true", help="Install port-specific udev rules")
    wake.add_argument("--undo", action="store_true", help="Restore previous settings and remove rules")
    wake.add_argument("--apply", action="store_true", help="Apply the displayed plan through sudo")
    wake.set_defaults(handler=_wake)
