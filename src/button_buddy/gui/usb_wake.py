"""Shared USB wake controls for guided setup and the manual device page."""
import tkinter as tk
from tkinter import ttk

from .. import quicksetup
from .commands import command
from .components import CYAN, MINT, WARN, button, checkbox, message, row
from .power_on import PowerOnCard


KINDS = {"controller": "USB controller", "receiver": "USB receiver",
         "bluetooth": "Bluetooth adapter", "hub": "USB hub", "usb": "Other USB device"}


def wake_label(state):
    return {"enabled": "On", "disabled": "Off", "unsupported": "Not supported",
            "unavailable": "Unavailable", "unreadable": "Unreadable"}.get(state, "Unknown")


def policy_label(device):
    policy = device.get("wake_policy", {})
    saved = policy.get("saved_state")
    if saved not in ("enabled", "disabled"):
        return "Not saved"
    return wake_label(saved) + (" · saved" if policy.get("persistent") else " · this session")


def editable_hubs(device):
    """Only the external hubs that the existing helper can manage."""
    policy = device.get("wake_policy", {})
    return [parent for parent in policy.get("parents", device.get("parents", []))
            if parent.get("kind") == "hub" and parent.get("editable", True)
            and parent.get("wakeup") in ("enabled", "disabled")]


def manageable(device):
    policy = device.get("wake_policy", {}) if device else {}
    return bool(policy.get("manageable") and policy.get("state", device.get("wakeup"))
                in ("enabled", "disabled") and not policy.get("reason"))


def setup_target(device):
    """Capture the chosen hardware before opening an authorization prompt."""
    return {"port": device["port"], "id": device["id"], "name": device.get("name") or "USB device",
            "hubs": tuple((hub["port"], hub["id"]) for hub in editable_hubs(device))}


def setup_problem(devices, target):
    """Verify observed settings; command success alone cannot finish setup."""
    if devices is None:
        return "USB wake settings could not be read. Refresh devices to check the result before continuing."
    device = next((item for item in devices if item["port"] == target["port"]), None)
    if not device:
        return "The selected adapter is no longer connected. Reconnect it, refresh devices and choose it again."
    if device["id"] != target["id"]:
        return "A different device is now on the selected USB port. Refresh devices and choose your adapter again."
    policy = device.get("wake_policy", {})
    if policy.get("reason"):
        return policy["reason"]
    if not manageable(device) or device.get("wakeup") != "enabled" or policy.get("state") != "enabled":
        return "USB wake is still off or unavailable. Review the adapter message, then retry enabling wake."
    if not (policy.get("managed") and policy.get("saved_state") == "enabled"
            and policy.get("persistent") and policy.get("managed_identity") == target["id"]):
        return "Wake is on, but its restart preference could not be confirmed. Retry to save wake for this adapter."
    hubs = editable_hubs(device)
    if tuple((hub["port"], hub["id"]) for hub in hubs) != target["hubs"]:
        return "The adapter's USB hub path changed. Refresh devices and choose the adapter again."
    if hubs and (not policy.get("include_parents") or any(hub["wakeup"] != "enabled" for hub in hubs)):
        return "An external USB hub is still off or was not saved. Retry to enable wake for the complete selected path."
    return ""


def wake_arguments(device, state, persistent, parents):
    args = ["wake", device["port"], "--state", state, "--id", device["id"], "--graphical", "--apply"]
    if persistent:
        args.append("--persist")
    if state == "enabled" and parents:
        args.append("--parents")
    return args


class WakeControls:
    """Apply one explicitly selected device policy, then read the observed state."""

    def __init__(self, app, parent, refresh, guided=False):
        self.app, self.refresh = app, refresh
        self.guided = guided
        self.device = None
        self.pane = ttk.Frame(parent)
        # Filled text takes its width from the page, not its wrapped lines.
        self.heading = ttk.Label(self.pane, text="Select a device to change USB wake.", foreground=CYAN,
                                 width=1, anchor="w", wraplength=650, justify="left")
        self.heading.pack(fill="x", pady=(5, 3))
        self.heading.bind("<Configure>", lambda event: self.heading.configure(wraplength=max(160, event.width - 4)))
        self.details = ttk.Label(self.pane, text="", width=1, anchor="w", wraplength=650, justify="left")
        self.details.pack(fill="x", pady=(0, 5))
        self.details.bind("<Configure>", lambda event: self.details.configure(wraplength=max(160, event.width - 4)))
        self.remember = tk.StringVar(value="1")
        self.parents = tk.StringVar(value="0")
        self.options = ttk.Frame(self.pane)
        if not guided:
            self.options.pack(fill="x")
        self.remember_box = checkbox(row(self.options), "Remember after restart", self.remember)
        self.remember_box.pack(anchor="w")
        self.parents_box = checkbox(row(self.options), "Also enable the external USB hubs shown above", self.parents)
        self.parents_box.pack(anchor="w")
        message(self.options, "Hub wake can affect other devices on that hub. Turning this device off restores "
                "its previous hub settings unless another saved controller still needs them. "
                "Root hubs and the host controller are shown for diagnosis only.")
        message(self.pane, "Your desktop may ask for administrator approval. Home and AppImage installations "
                "may ask twice on first use.")
        bar = row(self.options)
        self.toggle = button(bar, "Turn USB wake on", self.change, True)
        self.save = button(bar, "Save current choice", self.save_choice)
        self.restore_row = ttk.Frame(self.pane)
        if not guided:
            self.restore_row.pack(fill="x", pady=5)
        self.restore = button(self.restore_row, "Restore previous settings", self.undo)
        self.result = ttk.Label(self.pane, text="", foreground=MINT, width=1, anchor="w",
                                wraplength=650, justify="left")
        self.result.pack(fill="x", pady=4)
        self.result.bind("<Configure>", lambda event: self.result.configure(wraplength=max(160, event.width - 4)))
        self.power_on = PowerOnCard(self.pane)
        self.show(None)

    def show(self, device):
        previous = self.device
        self.device = device
        self.power_on.show_device(device)
        changed = not previous or not device or (previous.get("port"), previous.get("id")) != (
            device.get("port"), device.get("id"))
        if changed:
            self.result.configure(text="")
            self.parents.set("0")
        if not device:
            self.heading.configure(text="Select a device to change USB wake.")
            self.details.configure(text="")
            for control in (self.toggle, self.save, self.restore, self.parents_box, self.remember_box):
                control.state(["disabled"])
            if self.guided:
                self.heading.configure(text="Choose the adapter your controller uses.")
                self.restore_row.pack_forget()
            return
        policy = device.get("wake_policy", {})
        current = policy.get("state", device.get("wakeup", "unavailable"))
        self.heading.configure(text=f"{device.get('name') or 'USB device'} · USB wake {wake_label(current).lower()}")
        if changed:
            self.remember.set("1" if not policy.get("managed") or policy.get("persistent") else "0")
            self.parents.set("1" if policy.get("include_parents") else "0")
        lines = [f"{device['id']} on {device['port']} · {policy_label(device)}"]
        if policy.get("managed_identity") not in (None, device["id"]):
            lines.append(f"The saved wake policy belongs to {policy['managed_identity']}. "
                         "Restore removes that earlier policy without writing to this replacement device.")
        if device.get("kind") == "usb":
            lines.append("Unidentified USB device. Confirm this is your controller or receiver before changing it.")
        if device.get("kind") == "bluetooth":
            lines.append("This adapter's wake setting affects its Bluetooth devices together.")
        parents = policy.get("parents", device.get("parents", []))
        for parent in parents:
            scope = "external hub" if parent["kind"] == "hub" else "observe only"
            text = f"{parent['kind'].title()} {parent['port']}: {wake_label(parent['wakeup'])} ({scope})"
            if parent.get("managed_by"):
                text += " · shared with " + ", ".join(parent["managed_by"])
            lines.append(text)
        if policy.get("reason"):
            lines.append(policy["reason"])
        elif current not in ("enabled", "disabled"):
            lines.append("Linux does not expose a usable USB wake switch for this device.")
        self.details.configure(text="\n".join(lines))
        manageable = policy.get("manageable", False) and current in ("enabled", "disabled") and not self.app.busy
        self.toggle.configure(text="Turn USB wake off" if current == "enabled" else "Turn USB wake on")
        self.toggle.state(["!disabled" if manageable else "disabled"])
        self.save.state(["!disabled" if manageable else "disabled"])
        self.restore.state(["!disabled" if policy.get("managed") and not self.app.busy else "disabled"])
        self.remember_box.state(["!disabled" if manageable else "disabled"])
        can_edit_hubs = any(parent.get("editable", parent["kind"] == "hub" and
                                             parent["wakeup"] in ("enabled", "disabled")) for parent in parents)
        self.parents_box.state(["!disabled" if manageable and can_edit_hubs else "disabled"])

        if self.guided:
            self._show_guidance(device, current)

    def _show_guidance(self, device, current):
        policy = device.get("wake_policy", {})
        name = device.get("name") or "USB device"
        lines = [f"{name} · {device['id']} on USB {device['port']}."]
        if manageable(device):
            self.heading.configure(text="USB wake is off. Let’s enable it." if current == "disabled" else
                                   "USB wake is on. Let’s save it for restart.")
            action = "Use this adapter and enable wake" if current == "disabled" else "Use this adapter and save wake"
            lines.append(f"Choose {action} below. Button Buddy will enable wake for this adapter, "
                         "save the choice for restarts, then check the settings before continuing.")
            hubs = editable_hubs(device)
            if hubs:
                lines.append("It will also enable the external USB hubs on this path: " +
                             ", ".join(hub["port"] for hub in hubs) + ". Other devices on these hubs may also wake the PC.")
            if device.get("kind") == "usb":
                lines.append("Confirm this unfamiliar USB device is your controller or receiver before continuing.")
            if device.get("kind") == "bluetooth":
                lines.append("This adapter's wake setting affects all Bluetooth devices using it.")
            self.restore_row.pack_forget()
        else:
            self.heading.configure(text="This adapter needs attention before USB wake can be set up.")
            lines.append(policy.get("reason") or "Linux does not expose a usable USB wake switch for this adapter.")
            if policy.get("managed"):
                identity = policy.get("managed_identity")
                if identity and identity != device["id"]:
                    lines.append(f"The saved choice belongs to {identity}. Restore removes that earlier choice "
                                 "without writing to this replacement device.")
                lines.append("Choose Restore previous settings below, then retry setup for this adapter.")
                self.restore_row.pack(fill="x", pady=5, before=self.result)
            else:
                lines.append("Check the receiver's mode or USB connection, then refresh devices. "
                             "If another port is named above, restore that device's settings first. "
                             "You can choose another adapter or Skip USB wake to continue without changing it.")
                self.restore_row.pack_forget()
        self.details.configure(text="\n\n".join(lines))

    def _apply(self, args, success, completed=None):
        if self.app.busy:
            return
        self.toggle.state(["disabled"])
        self.save.state(["disabled"])
        self.restore.state(["disabled"])
        self.remember_box.state(["disabled"])
        self.parents_box.state(["disabled"])
        self.result.configure(text="Approve the desktop authentication prompt if requested.", foreground=CYAN)

        def work():
            try:
                command(*args)
                return None
            except quicksetup.ERRORS as exc:
                return str(exc)

        def done(error):
            # Always discard stale flags after either a successful write or a
            # partial failure. The backend reports rollback errors explicitly.
            text = f"USB {args[1]}: {error}" if error else success
            self.result.configure(text=text, foreground=WARN if error else MINT)
            if completed:
                completed(error, text)
            else:
                self.refresh(text)

        self.app.run("Updating USB wake", work, done)

    def change(self):
        self._set_choice(toggle=True)

    def save_choice(self):
        self._set_choice(toggle=False)

    def enable_setup(self, completed):
        """The guided action chooses persistence and the capable hub path."""
        device = self.device
        if self.app.busy or not manageable(device):
            return False
        args = wake_arguments(device, "enabled", True, bool(editable_hubs(device)))
        self._apply(args, f"Checking saved USB wake settings for {device['port']} ({device['id']})…", completed)
        return True

    def _set_choice(self, toggle):
        device = self.device
        if self.app.busy or not device:
            return
        policy = device.get("wake_policy", {})
        current = policy.get("state", device.get("wakeup"))
        if not policy.get("manageable") or current not in ("enabled", "disabled"):
            return
        target = ("disabled" if current == "enabled" else "enabled") if toggle else current
        args = wake_arguments(device, target, self.remember.get() == "1", self.parents.get() == "1")
        self._apply(args, f"USB {device['port']} ({device['id']}): wake set to {wake_label(target).lower()}. "
                    "Test physical wake separately; this setting alone cannot confirm it.")

    def undo(self):
        device = self.device
        if self.app.busy or not device:
            return
        policy = device.get("wake_policy", {})
        if not policy.get("managed"):
            return
        identity = policy.get("managed_identity") or device["id"]
        self._apply(["wake", device["port"], "--undo", "--id", identity, "--graphical", "--apply"],
                    f"USB {device['port']} (saved policy {identity}): previous wake settings restored on matching hardware.")
