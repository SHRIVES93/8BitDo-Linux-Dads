"""USB and Bluetooth pages for the shared desktop window."""
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .. import compatibility, reconnect
from .commands import command
from .components import INK, PANEL, button, checkbox, message, row, table
from .usb_wake import WakeControls

TRIGGERS = {"First Xbox/Guide/Home tap after connection": "xbox", "Controller reconnects": "connect"}


class DevicePages:
    def usb_page(self):
        pane = self.page("USB & receiver")
        bar = row(pane)
        button(bar, "Refresh devices", self.scan_usb, True)
        button(bar, "Guided setup", self.guided_setup)
        button(bar, "Check USB tools", lambda: self.open_system_checks("usb"))
        self.all_usb = tk.StringVar(value="0")
        other = checkbox(row(pane), "Show other USB devices too", self.all_usb)
        other.configure(command=self.scan_usb)
        other.pack(anchor="w")
        message(pane, "Connect a USB data cable or receiver. Select a device to see Linux input nodes and upstream hubs.")
        self.usb = table(row(pane), [("port", "Port", 80), ("name", "Device", 235),
                         ("id", "USB ID", 110), ("driver", "Driver", 110), ("wake", "Wake", 105)], 4)
        self.usb.bind("<<TreeviewSelect>>", self.show_usb)
        self.wake_controls = WakeControls(self, pane, self.scan_usb)
        self.wake_controls.pane.pack(fill="x")
        self.report = ScrolledText(pane, height=6, bg=PANEL, fg=INK, relief="flat",
                                   padx=10, pady=8, font=("monospace", 10), wrap="word")
        self.report.pack(fill="both", expand=True, pady=5)
        controls = row(pane)
        ttk.Label(controls, text="Refresh TV when").pack(side="left", padx=(0, 10))
        self.refresh_trigger = ttk.Combobox(controls, state="readonly", values=list(TRIGGERS), width=29)
        self.refresh_trigger.set("Choose a trigger")
        self.refresh_trigger.pack(side="left", padx=(0, 10))
        self.refresh_trigger.bind("<<ComboboxSelected>>", self.select_trigger)
        self.trigger_apply = button(controls, "Apply trigger", self.enable_reconnect, True)
        self.trigger_apply.state(["disabled"])
        controls = row(pane)
        button(controls, "Check status", lambda: self.run("Checking reconnect service",
               lambda: command("reconnect", "status"), self.report_text))
        button(controls, "Turn off controller refresh", self.disable_reconnect)
        self.usb_data = {}
        self.usb_problems = []
        self.controller_unit = {"state": "unknown", "id": None, "trigger": None}
        self.report_text("Looking for controllers…")

    def select_trigger(self, _event=None):
        selected = self.usb.selection()
        device = self.usb_data.get(selected[0], {}) if selected else {}
        ready = (self.refresh_trigger.get() in TRIGGERS and device.get("id", "").startswith("2dc8:")
                 and self.controller_unit["state"] in ("missing", "pristine"))
        self.trigger_apply.state(["!disabled" if ready else "disabled"])

    def enable_reconnect(self):
        if self.busy:
            return
        trigger = TRIGGERS.get(self.refresh_trigger.get())
        if not trigger or self.controller_unit["state"] not in ("missing", "pristine"):
            self.notice("Check the receiver and choose a refresh trigger first.")
            return
        port = self.selected(self.usb)
        if not port:
            return
        device = self.usb_data[port]
        if not device["id"].startswith("2dc8:"):
            self.notice("Choose an 8BitDo device.")
            return
        prompt = ("Refresh the TV on the first standalone Xbox/Guide/Home tap after connecting? "
                  "Steam can also respond to this tap. " if trigger == "xbox" else
                  "Refresh the TV automatically when the gamepad input reappears, without pressing Xbox/Guide/Home? ")
        if not messagebox.askyesno("Choose TV refresh trigger?",
                prompt + f"This selects USB port {port}, replaces the current watcher and starts at login. "
                "All screens turn off for two seconds. HDMI audio may briefly cut out. "
                "The PC must already be awake.",
                default="no", parent=self.root):
            return
        self.run("Enabling TV refresh",
                 lambda: command("reconnect", "enable", "--id", device["id"], "--port", port,
                                 "--trigger", trigger, "--apply"),
                 lambda _: self.scan_usb("Controller refresh updated."))

    def disable_reconnect(self):
        if self.busy:
            return
        if messagebox.askyesno("Stop the TV watcher?",
                "Stop and remove the controller TV refresh service?",
                default="no", parent=self.root):
            self.run("Stopping reconnect refresh",
                     lambda: command("reconnect", "disable", "--apply"),
                     lambda _: self.scan_usb("Controller refresh turned off."))

    def report_text(self, text):
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("end", text)
        self.report.configure(state="disabled")

    def scan_usb(self, notice=None):
        flags = ("--all",) if self.all_usb.get() == "1" else ()

        def read():
            problems = []
            try:
                devices = command("devices", *flags, "--json", as_json=True)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                devices = None
                problems.append(f"USB device refresh: {exc}")
            try:
                unit = reconnect.inspect_unit()
            except (OSError, ValueError) as exc:
                unit = {"state": "unknown", "id": None, "trigger": None}
                problems.append(f"Controller refresh status: {exc}")
            return devices, unit, problems

        def update(result):
            devices, self.controller_unit, problems = result
            self.usb_problems = problems
            previous = self.usb.selection()
            prior = self.usb_data.get(previous[0]) if previous else None
            self.usb.delete(*self.usb.get_children())
            self.usb_data = {d["port"]: d for d in devices or ()}
            for port, d in self.usb_data.items():
                self.usb.insert("", "end", iid=port, values=(port, d["name"] or "USB device", d["id"],
                                ", ".join(d["drivers"]) or "Unbound", d["wakeup"]))
            self.zoom.fit_columns(self.usb)
            current = self.usb_data.get(previous[0]) if previous else None
            if prior and current and prior["id"] == current["id"]:
                self.usb.selection_set(previous[0])
                self.show_usb(None)
            else:
                self.wake_controls.show(None)
                self.refresh_trigger.set("Choose a trigger")
                self.trigger_apply.state(["disabled"])
                self.report_text("Select your controller or adapter, then choose Guided setup to configure it."
                                 if devices else
                                 "No matching USB devices found. Check the cable and controller mode, "
                                 "or open Bluetooth for wireless pairing.")
            if problems:
                unit = self.controller_unit
                if unit["state"] == "pristine":
                    trigger = next((label for label, value in TRIGGERS.items() if value == unit["trigger"]),
                                   "older reconnect trigger")
                    observed = "Saved TV trigger: " + trigger + "."
                elif unit["state"] == "missing":
                    observed = "No saved controller refresh trigger."
                else:
                    observed = "Saved controller refresh state needs review. Check status before applying changes."
                self.report_text("\n\n".join((notice or "Device refresh incomplete.", *problems, observed,
                                             "Choose Refresh devices to try again.")))
                self.notice((notice + " " if notice else "") + "Some details could not be refreshed. Check again.")
            else:
                self.notice(notice or f"USB devices found: {len(devices)}")
        self.run(notice + " Refreshing details" if notice else "Reading USB devices", read, update)

    def selected(self, tree):
        if tree.selection():
            return tree.selection()[0]
        self.notice("Select a device first.")
        return None

    def show_usb(self, _event):
        selection = self.usb.selection()
        if not selection:
            return
        port = selection[0]
        if port not in self.usb_data:
            return
        item = self.usb_data[port]
        self.wake_controls.show(item)
        unit = self.controller_unit
        trigger = (unit["trigger"] if unit["state"] == "pristine" and unit["id"] == item["id"]
                   and unit.get("port") in (None, port) else None)
        self.refresh_trigger.set(next((name for name, value in TRIGGERS.items() if value == trigger),
                                      "Choose a trigger"))
        self.select_trigger()
        lines = ["Gamepad inputs: " + (", ".join(item["gamepads"]) or "None identified"),
                 "All inputs: " + (", ".join(item["inputs"]) or "None")]
        if trigger:
            lines.append("Saved TV trigger: " + {"xbox": "first Xbox/Guide/Home tap", "connect": "controller reconnects",
                                                "legacy": "older reconnect trigger; choose and apply to update"}[trigger])
            lines.append(f"Saved receiver connection: USB port {port}." if unit.get("port") else
                         "Older watcher has no saved USB port. Apply a trigger to keep it on this receiver.")
        elif unit["state"] == "pristine" and unit.get("port"):
            lines.append(f"The saved TV watcher uses USB port {unit['port']}. Apply a trigger to change its receiver.")
        elif unit["state"] in ("modified", "foreign", "unknown"):
            lines.append("Controller refresh needs manual review. The existing service will not be replaced.")
        lines.append(compatibility.lookup(item["id"]))
        for hub in item["parents"]:
            lines.append(f"{hub['kind'].title()} {hub['port']}   {hub['wakeup']}")
        if item["xpad_candidate"] and not item["gamepads"]:
            lines.append("Controller input is not ready. Choose Guided setup to check and apply "
                         "supported driver setup for this device.")
        if self.usb_problems:
            lines.extend(("", *self.usb_problems, "Choose Refresh devices to try again."))
        self.report_text("\n".join(lines))

    def guided_setup(self):
        if self.busy:
            return
        port = self.selected(self.usb)
        if not port:
            return
        device = self.usb_data.get(port)
        if not device or device.get("port") != port or not device.get("id"):
            self.notice("Refresh devices and select the controller or adapter you want to set up.")
            return
        self.quick.start_with_device(port, device["id"])

    def bluetooth_page(self):
        pane = self.page("Bluetooth")
        bar = row(pane)
        button(bar, "Scan for 10 seconds", lambda: self.scan_bt("scan"), True)
        button(bar, "Known devices", lambda: self.scan_bt("list"))
        button(bar, "Check Bluetooth tools", lambda: self.open_system_checks("bluetooth"))
        message(pane, "Enable Bluetooth and put the controller in pairing mode. Check the address before connecting. "
                "Results can include cached devices and other nearby hardware.")
        self.bt = table(row(pane), [("name", "Device", 205), ("address", "Address", 175),
                        ("paired", "Paired", 84), ("connected", "Connected", 113), ("trusted", "Trusted", 85)], 6)
        self.trust = tk.StringVar(value="0")
        checkbox(row(pane), "Trust this device for future connections", self.trust).pack(side="left")
        bar = row(pane)
        button(bar, "Pair & connect", lambda: self.connect("pair"), True)
        button(bar, "Reconnect", lambda: self.connect("connect"))

    def scan_bt(self, action):
        def populate(devices):
            self.bt.delete(*self.bt.get_children())
            for d in devices:
                states = ["Yes" if d[k] else "No" for k in ("paired", "connected", "trusted")]
                self.bt.insert("", "end", iid=d["address"], values=(d["name"], d["address"], *states))
            self.zoom.fit_columns(self.bt)
            self.notice(f"Bluetooth devices found: {len(devices)}")
        self.run("Finding Bluetooth devices", lambda: command("bluetooth", action, "--json", as_json=True), populate)

    def connect(self, action):
        address = self.selected(self.bt)
        if not address:
            return
        args = ["bluetooth", action, address]
        if self.trust.get() == "1":
            args.append("--trust")
        self.trust.set("0")

        def finished(result):
            messagebox.showinfo("Bluetooth", result.splitlines()[-1], parent=self.root)
            self.scan_bt("list")

        self.run(f"Connecting to {address}. Check for a Bluetooth pairing prompt", lambda: command(*args), finished)
