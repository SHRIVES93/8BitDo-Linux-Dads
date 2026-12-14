"""Read-only motherboard guidance, separate from a receiver's Linux wake policy."""
from tkinter import ttk

from .. import power_on
from .components import CYAN, MINT, MUTED, WARN, ScrollablePage, button, row


def hardware_label(identity):
    """Keep the detected model and firmware visible before opening the details."""
    lines = []
    if identity.get("product_name"):
        lines.append("System: " + " ".join(filter(None, (
            identity.get("sys_vendor"), identity["product_name"]))))
    if identity.get("board_name"):
        model = "Motherboard: " + " ".join(filter(None, (
            identity.get("board_vendor"), identity["board_name"])))
        if identity.get("board_version"):
            model += " · revision " + identity["board_version"]
        lines.append(model)
    elif identity.get("board_version"):
        lines.append("Motherboard revision: " + identity["board_version"] + " · model not reported")
    elif not lines:
        lines.append("Motherboard: not reported by this system")
    bios = identity.get("bios_version") or "not reported"
    if identity.get("bios_date"):
        bios += " · " + identity["bios_date"]
    return "\n".join((*lines, "BIOS: " + bios))


def guidance(data):
    """Give a useful next step without turning documentation into a test pass."""
    lines = [data["summary"], "", data["bios_scope"],
             "Current firmware settings: not checked. Button Buddy does not change BIOS settings."]
    if data["settings"]:
        lines.extend(("", "Documented BIOS steps"))
        lines.extend(f"{number}. {text}" for number, text in enumerate(data["settings"], 1))
    if data["limitations"]:
        lines.extend(("", *data["limitations"]))
    if data["status"] == "unsupported":
        lines.extend(("", "Next step",
                      "Use the separate sleep-wake setup above, then try the controller in Test & finish. "
                      "Shutdown support does not determine whether this controller can wake the PC from sleep."))
    else:
        lines.extend(("", "Optional shutdown test",
                      "This test closes the app. Its result is not recorded automatically."))
        if data["status"] == "unknown":
            lines.append("You can try your current settings. A failed attempt does not prove the motherboard "
                         "lacks USB power-on support.")
        else:
            lines.append("Review the documented BIOS steps first. Even with these settings, the receiver "
                         "still needs its own test.")
        lines.extend((
            "1. Save your work. Keep the selected receiver in the same USB port and keep standby power "
            "available. For a desktop, leave its power supply plugged in and switched on. "
            "Have the power button available as a fallback.",
            "2. Choose Shut Down from your desktop and wait for the PC to turn off. Try suspend is a "
            "different test.",
            "3. Turn on the selected controller, let it reconnect and use its wake control if it has one. "
            "A Steam Input shortcut cannot run while the PC is off.",
            "4. If the controller starts a new boot, shutdown wake worked for that receiver, USB port, "
            "firmware and settings. If you needed the power button, this attempt did not work. "
            "A lit receiver or restored TV picture alone is not a successful power-on test.",
        ))
    if data["sources"]:
        lines.extend(("", "Manufacturer sources"))
        lines.extend(source["title"] + "\n" + source["url"] for source in data["sources"])
    return "\n\n".join(line for line in lines if line)


def _relayout(widget):
    # Canvas windows have explicit dimensions. A disclosure can change the
    # content's requested height without resizing that window or emitting its
    # Configure event. Only the nearest viewport owns this content extent;
    # relaying it to outer viewports can feed allocation changes back here.
    ancestor = widget.master
    while ancestor is not None:
        if isinstance(ancestor, ScrollablePage):
            ancestor.schedule_layout()
            return
        ancestor = getattr(ancestor, "master", None)


def _label(parent, text, color=MUTED):
    # Let the parent allocate width. A natural text width feeds each wrapped
    # line back into the canvas size request; height still follows wraplength.
    label = ttk.Label(parent, text=text, foreground=color, width=1, anchor="w",
                      wraplength=650, justify="left")
    label.pack(fill="x", pady=(3, 5))
    pending = None

    def fit():
        nonlocal pending
        pending = None
        if not label.winfo_exists() or not label.winfo_viewable() or label.winfo_width() <= 1:
            return
        width = max(160, label.winfo_width() - 4)
        if float(label.cget("wraplength")) != width:
            label.configure(wraplength=width)
            _relayout(label)

    def schedule(_event):
        nonlocal pending
        if pending is None:
            pending = label.after_idle(fit)

    def destroy(event):
        nonlocal pending
        if event.widget is label and pending is not None:
            label.after_cancel(pending)
            pending = None

    # Map and unchanged-percent zoom can restore the cached wrap without
    # resizing this label. Refit once the geometry work has settled.
    for event in ("<Configure>", "<Map>", "<<AppZoomApplied>>"):
        label.bind(event, schedule)
    label.bind("<Destroy>", destroy, add="+")
    return label


class PowerOnCard:
    """A compact automatic check with in-app guidance and no setup side effects."""

    def __init__(self, parent):
        # DMI and the packaged catalog are small local reads. Firmware cannot
        # change within this app session; selection changes only update scope.
        self.data = power_on.report()
        self.expanded = False
        self.pane = ttk.Frame(parent)
        self.pane.pack(fill="x", pady=(8, 4))
        ttk.Separator(self.pane).pack(fill="x", pady=(0, 5))
        self.heading = _label(self.pane, "Power on after shutdown", CYAN)
        color = {"documented": MINT, "unsupported": WARN}.get(self.data["status"], CYAN)
        self.verdict = _label(self.pane, self.data["title"], color)
        self.hardware = _label(self.pane, hardware_label(self.data["identity"]))
        self.receiver = _label(self.pane, "", CYAN)
        self.toggle = button(row(self.pane), "Show power-on guidance", self.toggle_details)
        self.body = ttk.Frame(self.pane)
        self.detail = _label(self.body, guidance(self.data))
        self.show_device(None)

    def show_device(self, device):
        if device:
            name = device.get("name") or "USB device"
            text = f"Receiver power-on: not tested · {name} ({device['id']}) on USB {device['port']}."
        else:
            text = "Receiver power-on: not tested. Choose your controller's adapter above."
        text += "\nSleep wake and shutdown power-on are separate checks."
        if self.receiver.cget("text") != text:
            self.receiver.configure(text=text)
            _relayout(self.pane)

    def toggle_details(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.body.pack(fill="x", pady=(0, 5))
        else:
            self.body.pack_forget()
        self.toggle.configure(text="Hide power-on guidance" if self.expanded else "Show power-on guidance")
        _relayout(self.pane)
