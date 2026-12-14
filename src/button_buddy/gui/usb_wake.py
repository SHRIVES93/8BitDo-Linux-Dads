"""Shared USB wake controls for guided setup and the manual device page."""
import tkinter as tk
from tkinter import ttk

from .. import quicksetup
from .commands import command
from .components import CYAN, MINT, WARN, button, checkbox, message, row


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


class WakeControls:
    """Apply one explicitly selected device policy, then read the observed state."""

    def __init__(self, app, parent, refresh):
        self.app, self.refresh = app, refresh
        self.device = None
        self.pane = ttk.Frame(parent)
        self.heading = ttk.Label(self.pane, text="Select a device to change USB wake.", foreground=CYAN,
                                 wraplength=650, justify="left")
        self.heading.pack(fill="x", pady=(5, 3))
        self.heading.bind("<Configure>", lambda event: self.heading.configure(wraplength=max(160, event.width - 4)))
        self.details = ttk.Label(self.pane, text="", wraplength=650, justify="left")
        self.details.pack(fill="x", pady=(0, 5))
        self.details.bind("<Configure>", lambda event: self.details.configure(wraplength=max(160, event.width - 4)))
        self.remember = tk.StringVar(value="1")
        self.parents = tk.StringVar(value="0")
        self.remember_box = checkbox(row(self.pane), "Remember after restart", self.remember)
        self.remember_box.pack(anchor="w")
        self.parents_box = checkbox(row(self.pane), "Also enable the external USB hubs shown above", self.parents)
        self.parents_box.pack(anchor="w")
        message(self.pane, "Hub wake can affect other devices on that hub. Turning this device off restores "
                "its previous hub settings unless another saved controller still needs them. "
                "Root hubs and the host controller are shown for diagnosis only.")
        message(self.pane, "Your desktop may ask for administrator approval. A home or AppImage install also "
                "installs its wake helper on first use.")
        bar = row(self.pane)
        self.toggle = button(bar, "Turn USB wake on", self.change, True)
        self.save = button(bar, "Save current choice", self.save_choice)
        self.restore = button(row(self.pane), "Restore previous settings", self.undo)
        self.result = ttk.Label(self.pane, text="", foreground=MINT, wraplength=650, justify="left")
        self.result.pack(fill="x", pady=4)
        self.result.bind("<Configure>", lambda event: self.result.configure(wraplength=max(160, event.width - 4)))
        self.show(None)

    def show(self, device):
        previous = self.device
        self.device = device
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
        editable_hubs = any(parent.get("editable", parent["kind"] == "hub" and
                                              parent["wakeup"] in ("enabled", "disabled")) for parent in parents)
        self.parents_box.state(["!disabled" if manageable and editable_hubs else "disabled"])

    def _apply(self, args, success):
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
            self.refresh(text)

        self.app.run("Updating USB wake", work, done)

    def change(self):
        self._set_choice(toggle=True)

    def save_choice(self):
        self._set_choice(toggle=False)

    def _set_choice(self, toggle):
        device = self.device
        if self.app.busy or not device:
            return
        policy = device.get("wake_policy", {})
        current = policy.get("state", device.get("wakeup"))
        if not policy.get("manageable") or current not in ("enabled", "disabled"):
            return
        target = ("disabled" if current == "enabled" else "enabled") if toggle else current
        args = ["wake", device["port"], "--state", target, "--id", device["id"], "--graphical", "--apply"]
        if self.remember.get() == "1":
            args.append("--persist")
        if target == "enabled" and self.parents.get() == "1":
            args.append("--parents")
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
