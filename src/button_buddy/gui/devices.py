"""USB and Bluetooth pages for the shared desktop window."""
import shlex
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .. import compatibility
from .commands import TOOL, command
from .components import INK, PANEL, button, checkbox, message, row, table


class DevicePages:
    def usb_page(self):
        pane = self.page("USB & receiver")
        bar = row(pane)
        button(bar, "Refresh devices", self.scan_usb, True)
        button(bar, "Preview wake path", self.preview)
        button(bar, "Copy command", self.copy_plan)
        button(bar, "Check USB tools", lambda: self.toggle_dependencies("usb"))
        message(pane, "Connect a USB data cable or receiver. Select a device to see Linux input nodes and upstream hubs.")
        self.usb = table(row(pane), [("port", "Port", 80), ("name", "Device", 235),
                         ("id", "USB ID", 110), ("driver", "Driver", 110), ("wake", "Wake", 105)], 4)
        self.usb.bind("<<TreeviewSelect>>", self.show_usb)
        self.report = ScrolledText(pane, height=6, bg=PANEL, fg=INK, relief="flat",
                                   padx=10, pady=8, font=("monospace", 10), wrap="word")
        self.report.pack(fill="both", expand=True, pady=5)
        controls = row(pane)
        button(controls, "Use Xbox button", self.enable_reconnect, True)
        button(controls, "Refresh on reconnect", lambda: self.enable_reconnect("connect"))
        button(controls, "Status", lambda: self.run("Checking reconnect service",
               lambda: command("reconnect", "status"), self.report_text))
        button(controls, "Stop watcher", self.disable_reconnect)
        self.usb_data = {}
        self.report_text("Looking for controllers…")

    def enable_reconnect(self, trigger="xbox"):
        port = self.selected(self.usb)
        if not port:
            return
        device = self.usb_data[port]
        if not device["id"].startswith("2dc8:"):
            self.notice("Choose an 8BitDo device.")
            return
        prompt = ("Refresh the TV on the first standalone Xbox tap after connecting? "
                  "Steam can also respond to this tap. " if trigger == "xbox" else
                  "Refresh the TV automatically when the gamepad input reappears, without pressing Xbox? ")
        if not messagebox.askyesno("Choose TV refresh trigger?",
                prompt + "This replaces the current watcher and starts at login. "
                "All screens turn off for two seconds. HDMI audio may briefly cut out. "
                "The PC must already be awake.",
                default="no", parent=self.root):
            return
        self.run("Enabling TV refresh",
                 lambda: command("reconnect", "enable", "--id", device["id"], "--trigger", trigger, "--apply"),
                 self.report_text)

    def disable_reconnect(self):
        if messagebox.askyesno("Stop the TV watcher?",
                "Stop and remove the controller TV refresh service?",
                default="no", parent=self.root):
            self.run("Stopping reconnect refresh",
                     lambda: command("reconnect", "disable", "--apply"), self.report_text)

    def report_text(self, text):
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("end", text)
        self.report.configure(state="disabled")

    def scan_usb(self):
        def update(devices):
            self.usb.delete(*self.usb.get_children())
            self.usb_data = {d["port"]: d for d in devices}
            for port, d in self.usb_data.items():
                self.usb.insert("", "end", iid=port, values=(port, d["name"] or "USB device", d["id"],
                                ", ".join(d["drivers"]) or "Unbound", d["wakeup"]))
            if devices:
                self.usb.selection_set(devices[0]["port"])
            else:
                self.report_text("No matching USB devices found. Check the cable and controller mode, "
                                 "or open Bluetooth for wireless pairing.")
            self.notice(f"USB devices found: {len(devices)}")
        self.run("Reading USB devices", lambda: command("devices", "--json", as_json=True), update)

    def selected(self, tree):
        if tree.selection():
            return tree.selection()[0]
        self.notice("Select a device first.")
        return None

    def show_usb(self, _event):
        port = self.selected(self.usb)
        if port not in self.usb_data:
            return
        item = self.usb_data[port]
        lines = ["Gamepad inputs: " + (", ".join(item["gamepads"]) or "None identified"),
                 "All inputs: " + (", ".join(item["inputs"]) or "None")]
        lines.append(compatibility.lookup(item["id"]))
        for hub in item["parents"]:
            lines.append(f"{hub['kind'].title()} {hub['port']}   {hub['wakeup']}")
        if item["xpad_candidate"]:
            lines.append("Preview driver setup in a terminal: " + shlex.join([str(TOOL), "driver", port]))
        self.report_text("\n".join(lines))

    def preview(self):
        port = self.selected(self.usb)
        if port:
            self.run("Inspecting wake policy", lambda: command("wake", port, "--parents"), self.report_text)

    def copy_plan(self):
        port = self.selected(self.usb)
        if port:
            self.root.clipboard_clear()
            self.root.clipboard_append(shlex.join([str(TOOL), "wake", port, "--parents"]))
            self.notice("Preview command copied. Review it in a terminal before adding --apply.")

    def bluetooth_page(self):
        pane = self.page("Bluetooth")
        bar = row(pane)
        button(bar, "Scan for 10 seconds", lambda: self.scan_bt("scan"), True)
        button(bar, "Known devices", lambda: self.scan_bt("list"))
        button(bar, "Check Bluetooth tools", lambda: self.toggle_dependencies("bluetooth"))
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
