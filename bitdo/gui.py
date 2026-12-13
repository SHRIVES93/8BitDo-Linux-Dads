"""Desktop frontend. Long-running commands use one worker, never the Tk thread."""
from concurrent.futures import ThreadPoolExecutor
import json
import shlex
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from . import APP_NAME, PROJECT, ROOT, VERSION, config, dependencies, display, shortcut

TOOL = ROOT / "bin/8bitdo-linux"
BG = "#101619"
PANEL = "#192328"
INK = "#edf6f6"
MUTED = "#adc0c4"
MINT = "#49efb7"
CYAN = "#53ddef"
WARN = "#ffbc6c"
DISPLAY_KEYS = ("WAKE_DISPLAY", "REFRESH_DISPLAY_DPMS", "REFRESH_DISPLAY_MODE")
DISPLAY_ACTIONS = {
    "Leave screens unchanged": ("0", "0", "0"),
    "Wake all screens (Plasma Wayland)": ("1", "0", "0"),
    "Refresh all screens (off for 2 seconds, then on)": ("0", "1", "0"),
    "Temporarily switch resolution or refresh rate": ("0", "0", "1"),
    "Wake all screens, then switch modes": ("1", "0", "1"),
}
REFRESH_NOTICE = ("Plasma Wayland will turn ALL screens off for two seconds, then back on. "
                  "This can briefly interrupt HDMI audio. No resolution change is requested.")


def command(*args, as_json=False):
    result = subprocess.run([sys.executable, str(TOOL), *args], text=True,
                            errors="replace", capture_output=True, timeout=135,
                            stdin=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Command failed")
    if as_json:
        return json.loads(result.stdout)
    return (result.stdout + result.stderr).strip()


def checkbox(parent, label, variable):
    return ttk.Checkbutton(parent, text=label, variable=variable, onvalue="1", offvalue="0")


def row(parent):
    box = ttk.Frame(parent)
    box.pack(fill="x", pady=5)
    return box


def button(parent, label, action, primary=False):
    item = ttk.Button(parent, text=label, command=action,
                      style="Primary.TButton" if primary else "TButton")
    item.pack(side="left", padx=(0, 8))
    return item


def message(parent, text, color=MUTED):
    ttk.Label(parent, text=text, foreground=color, wraplength=690,
              justify="left").pack(anchor="w", pady=(5, 8))


def table(parent, columns, height):
    tree = ttk.Treeview(parent, show="headings", selectmode="browse",
                        columns=[k for k, _, _ in columns], height=height)
    for key, label, width in columns:
        tree.heading(key, text=label)
        tree.column(key, width=width, minwidth=54)
    scroll = ttk.Scrollbar(parent, command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    return tree


class DependencyPanel:
    """Show one package plan for the selected features before asking for approval."""

    def __init__(self, app, body):
        self.app = app
        self.pane = ttk.Frame(body, padding=(12, 10))
        self.report = None
        ttk.Label(self.pane, text="Set up system tools", font=("sans", 14, "bold")).pack(anchor="w")
        message(self.pane, "Core tools and the desktop app are always checked. Choose the extra features "
                "you use. Clearing a selection never removes software.")
        choices = row(self.pane)
        self.options = {}
        self.selected = {}
        for name, label in (("bluetooth", "Bluetooth"), ("usb", "USB tools"), ("display", "Plasma display")):
            self.selected[name] = tk.BooleanVar()
            option = ttk.Checkbutton(choices, text=label, variable=self.selected[name], command=self.reset)
            option.pack(side="left", padx=(0, 18))
            self.options[name] = option
        actions = row(self.pane)
        self.check_btn = button(actions, "Check again", self.check)
        self.install_btn = button(actions, "Install missing packages", self.install, True)
        self.copy_btn = button(actions, "Copy terminal command", self.copy)
        self.summary = ScrolledText(self.pane, height=10, bg=PANEL, fg=INK, relief="flat", padx=10,
                                    pady=10, font=("monospace", 10), wrap="word", state="disabled")
        self.summary.pack(fill="both", expand=True, pady=(8, 0))

    def open(self, feature=None):
        defaults = dependencies.features()
        for name, value in self.selected.items():
            value.set(name in defaults or name == feature)
        self.pane.pack(expand=True, fill="both")
        self.check()

    def selection(self):
        return ("gui", *(name for name, value in self.selected.items() if value.get()))

    def write(self, text):
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("end", text)
        self.summary.configure(state="disabled")

    def reset(self, checking=False):
        self.report = None
        self.install_btn.state(["disabled"])
        self.copy_btn.state(["disabled"])
        if checking:
            self.write("Checking your system for the selected tools…")
        else:
            self.write("Select Check again to review the packages for these features.")
            self.app.notice("Selection changed.")

    def check(self):
        if not self.app.busy:
            features = self.selection()
            self.reset(checking=True)
            self.run("Checking dependencies", lambda: dependencies.check(features))

    def install(self):
        if self.app.busy or not self.report or not self.report["can_install"] or not self.report["packages"]:
            return
        features = self.selection()
        packages = tuple(self.report["packages"])
        prompt = ("Install these packages from your system repositories?\n\n" + ", ".join(packages) +
                  "\n\nYour package manager may also install required dependencies. "
                  "Your desktop may ask you to authenticate.")
        if messagebox.askyesno("Install missing packages?", prompt, default="no", parent=self.app.root):
            self.run("Installing packages and checking again", lambda: dependencies.install(features, packages))

    def run(self, label, operation):
        # Lock the selection while the worker checks it or applies the confirmed plan.
        controls = [*self.options.values(), self.check_btn, self.app.deps_btn]
        for control in controls:
            control.state(["disabled"])
        self.install_btn.state(["disabled"])
        self.copy_btn.state(["disabled"])

        def work():
            try:
                return operation()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                return exc

        def finish(report):
            for control in controls:
                control.state(["!disabled"])
            if isinstance(report, Exception):
                if self.report and self.report["command"]:
                    self.copy_btn.state(["!disabled"])
                self.write(f"{report}\n\nCheck again before retrying.")
                self.app.notice("Dependency setup was interrupted.")
                return
            self.report = report
            can_install = not report["ready"] and report["can_install"] and report["packages"]
            self.install_btn.state(["!disabled" if can_install else "disabled"])
            self.copy_btn.state(["!disabled" if report["command"] and not report["ready"] else "disabled"])
            self.write(report["summary"])
            self.app.notice("Selected dependencies are ready." if report["ready"] else "Review missing dependencies.")

        self.app.run(label, work, finish)

    def copy(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.report["command"])
        self.app.notice("Command copied. Review it in a terminal before running it.")


class ShortcutWizard:
    """Connect a Plasma command to Steam's Guide button without editing Steam files."""

    def __init__(self, app):
        self.app = app
        pane = app.page("Shortcut")
        steps = row(pane)
        self.labels, self.pages = [], []
        for name in ("1   Keyboard", "2   Steam Input", "3   Test"):
            label = ttk.Label(steps, text=name, font=("sans", 11, "bold"), padding=(12, 7))
            label.pack(side="left", fill="x", expand=True, padx=(0, 4))
            self.labels.append(label)
            self.pages.append(ttk.Frame(pane))

        keyboard, steam, test = self.pages
        message(keyboard, "Refresh the TV on demand with Xbox + X. Choose a keyboard shortcut for Plasma "
                "Wayland or keep the one that already runs your TV script.")
        bar = row(keyboard)
        self.key = ttk.Combobox(bar, state="readonly", values=shortcut.KEYS, width=22)
        self.key.set(shortcut.DEFAULT_KEY)
        self.key.pack(side="left", padx=(0, 10))
        self.key.bind("<<ComboboxSelected>>", self.reset)
        button(bar, "Check shortcut", self.check)
        button(bar, "Check display tools", lambda: app.toggle_dependencies("display"))
        self.feedback = ttk.Label(keyboard, wraplength=660, justify="left")
        self.feedback.pack(anchor="w", pady=10)
        bar = row(keyboard)
        self.create = button(bar, "Create shortcut", self.install, True)
        self.existing = button(bar, "Use existing shortcut", self.use_existing)
        self.delete = button(bar, "Remove shortcut", self.remove)
        self.reset()

        self.chord = ttk.Label(steam, foreground=CYAN, font=("sans", 14, "bold"))
        self.chord.pack(anchor="w", pady=6)
        message(steam, "Connect your controller. In Steam settings, open Controller → Guide Button Chord "
                "Layout → Edit Layout → Buttons. Show advanced settings if needed.")
        message(steam, "Check X before replacing its action. If you need to keep it, choose another free "
                "button and use that button in the test.", WARN)
        self.commands = ttk.Label(steam, wraplength=660, justify="left")
        self.commands.pack(anchor="w", pady=6)
        bar = row(steam)
        button(bar, "Open Steam settings", self.open_steam)
        button(bar, "Copy keys", self.copy_keys)
        bar = row(steam)
        button(bar, "Back", lambda: self.show(0))
        button(bar, "Continue to test", lambda: self.show(2), True)

        message(test, "Keep the PC awake for both checks. Each refresh turns all screens off for two "
                "seconds and then back on. HDMI audio may briefly drop out.", WARN)
        self.keyboard_test = ttk.Label(test, wraplength=660, justify="left")
        self.keyboard_test.pack(anchor="w", pady=6)
        message(test, "2. With Steam running, hold Xbox (Guide) and tap X. Check that the picture "
                "returns again. If only the keyboard works, check the Guide button layout in Steam.", INK)
        message(test, "If both checks pass, you can close this window. The manual shortcut works "
                "without the resume service.")
        bar = row(test)
        button(bar, "Back", lambda: self.show(1))
        button(bar, "Test display only", app.test_refresh)
        button(bar, "Manage shortcut", lambda: self.show(0), True)
        self.show(0)

    def show(self, index):
        self.step = index
        for i, (label, page) in enumerate(zip(self.labels, self.pages)):
            label.configure(foreground=MINT if i == index else MUTED, background=PANEL if i == index else BG)
            page.pack_forget()
        if index == 1:
            key = self.key.get()
            self.chord.configure(text=f"Xbox + X    →    {key}")
            self.commands.configure(text=(
                f"Assign Ctrl to X. Use the gear → Add Sub Command for Alt, Shift and {key[-1]} "
                "one at a time. Leave Cycle Commands off so the keys fire together. Save in Steam."
            ))
            self.keyboard_test.configure(text=f"1. Press {key} on the keyboard. Wait for the picture to return.")
        self.pages[index].pack(fill="both", expand=True)

    def reset(self, _event=None):
        self.state = None
        self.feedback.configure(text="Check that the chosen keys are available before creating a shortcut.",
                                foreground=MUTED)
        self.create.configure(state="disabled")
        self.existing.configure(text="Use existing shortcut")
        self.delete.configure(state="disabled")

    def display_result(self, result):
        self.state = result["state"]
        installed = self.state == "installed"
        text = result["message"]
        if installed:
            self.key.set(result["key"])
        if result["legacy"]:
            text += "\nFound refresh-tv.sh. If it already works, keep your current shortcut."
        self.feedback.configure(text=text, foreground=MINT if self.state in ("available", "installed") else WARN)
        self.create.configure(state="normal" if self.state == "available" else "disabled")
        self.existing.configure(text="Continue to Steam" if installed else "Use existing shortcut")
        self.delete.configure(state="normal" if installed else "disabled")

    def check(self):
        key = self.key.get()
        self.reset()
        self.app.run("Checking Plasma shortcuts", lambda: shortcut.inspect(key),
                     lambda result: self.display_result(result) if key == self.key.get() else None)

    def install(self):
        key = self.key.get()
        if self.state != "available" or self.app.busy or not messagebox.askyesno(
                "Create Plasma shortcut?", f"Register {key} for your account? When you use it, "
                + REFRESH_NOTICE, default="no", parent=self.app.root):
            return

        def done(result):
            self.display_result(result)
            if self.state == "installed":
                self.show(1)

        self.reset()
        self.app.run("Registering Plasma shortcut", lambda: shortcut.install(key), done)

    def use_existing(self):
        if self.app.busy:
            return
        if self.state == "installed" or messagebox.askyesno(
                "Keep existing shortcut?", f"Does {self.key.get()} already refresh your TV? "
                "Continue without changing any Plasma shortcuts.", default="no", parent=self.app.root):
            self.show(1)

    def remove(self):
        if self.state == "installed" and not self.app.busy and messagebox.askyesno(
                "Remove Plasma shortcut?", f"Remove the {APP_NAME} shortcut for {self.key.get()}? "
                "Your Steam layout and personal scripts will stay in place.", default="no", parent=self.app.root):
            self.reset()
            self.app.run("Removing Plasma shortcut", shortcut.remove, self.display_result)

    def open_steam(self):
        self.app.run("Opening Steam settings", shortcut.open_steam, self.app.notice)

    def copy_keys(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.key.get())
        self.app.notice("Key combination copied. Assign the individual keys in Steam Input.")


class App:
    def __init__(self, root, worker):
        self.root, self.worker = root, worker
        self.busy = False
        root.title(APP_NAME)
        root.configure(bg=BG)
        root.minsize(725, 554)
        root.geometry("800x620")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=INK, fieldbackground=PANEL,
                        bordercolor=BG, darkcolor=BG, lightcolor=BG, font=("sans", 11))
        style.configure("TButton", background="#27383f", padding=(12, 8))
        style.map("TButton", background=[("active", "#40545e")])
        style.configure("Primary.TButton", background=MINT, foreground="#052a25")
        style.map("Primary.TButton", background=[("active", "#8bfad4")])
        style.configure("TNotebook.Tab", padding=(17, 9), foreground=MUTED)
        style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", CYAN)])
        style.configure("Treeview", background=PANEL, rowheight=31)
        style.configure("Treeview.Heading", background="#253239", foreground=MUTED, padding=5)
        style.map("Treeview", background=[("selected", "#0f6468")])
        style.map("TCheckbutton", background=[("active", BG)])
        for widget in ("TEntry", "TCombobox", "TSpinbox"):
            style.configure(widget, padding=5, insertcolor=INK, arrowcolor=INK, background=PANEL)
            style.map(widget, fieldbackground=[("readonly", PANEL)], foreground=[("readonly", INK)])
        body = ttk.Frame(root, padding=(20, 10))
        body.pack(fill="both", expand=True)
        header = row(body)
        image_path = ROOT / "assets/8bitdo-linux-icon.png"
        self.icon = tk.PhotoImage(file=str(image_path))
        root.iconphoto(True, self.icon)
        self.small = self.icon.subsample(8)
        ttk.Label(header, image=self.small).pack(side="left")
        title = ttk.Frame(header)
        title.pack(side="left", padx=12)
        ttk.Label(title, text=APP_NAME, foreground="#fff1d6",
                  font=("monospace", 19, "bold")).pack(anchor="w")
        ttk.Label(title, text=PROJECT, foreground=CYAN,
                  font=("monospace", 10, "bold")).pack(anchor="w")
        ttk.Label(header, text=f"v{VERSION}   PREVIEW", foreground=MINT).pack(side="right")
        self.deps_btn = ttk.Button(header, text="Dependencies", command=self.toggle_dependencies)
        self.deps_btn.pack(side="right", padx=12)
        self.status = ttk.Label(body, foreground=MINT, wraplength=680, padding=(0, 8))
        self.status.pack(side="bottom", fill="x")
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(expand=True, fill="both")
        self.usb_page()
        self.bluetooth_page()
        self.options_page()
        self.service_page()
        self.shortcut_wizard = ShortcutWizard(self)
        self.setup = DependencyPanel(self, body)
        self.scan_usb()

    def toggle_dependencies(self, feature=None):
        if self.busy:
            self.root.bell()
            return
        if self.setup.pane.winfo_manager():
            self.setup.pane.pack_forget()
            self.tabs.pack(expand=True, fill="both")
            self.deps_btn.configure(text="Dependencies")
            self.notice("Ready")
            if self.tabs.index("current") == 4 and self.shortcut_wizard.step == 0:
                self.shortcut_wizard.check()
        else:
            self.tabs.pack_forget()
            self.deps_btn.configure(text="Back to app")
            self.setup.open(feature)

    def page(self, title):
        pane = ttk.Frame(self.tabs, padding=(12, 10))
        self.tabs.add(pane, text=title)
        return pane

    def notice(self, text):
        self.status.configure(text=text, foreground=MINT)

    def run(self, label, work, done):
        if self.busy:
            self.root.bell()
            return
        self.busy = True
        self.notice(label + "…")
        self.root.configure(cursor="watch")
        future = self.worker.submit(work)

        def finish():
            if not future.done():
                self.root.after(100, finish)
                return
            self.busy = False
            self.root.configure(cursor="")
            self.notice("Ready")
            try:
                done(future.result())
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
                self.status.configure(text="Action failed", foreground=WARN)
                messagebox.showerror(APP_NAME, str(exc), parent=self.root)

        self.root.after(100, finish)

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
        self.usb_data = {}
        self.report_text("Looking for controllers…")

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

    def options_page(self):
        pane = self.page("After resume")
        self.values = {k: tk.StringVar(value=v) for k, v in config.load().items()}
        v = self.values
        bar = row(pane)
        ttk.Label(bar, text="Delay in seconds").pack(side="left")
        ttk.Spinbox(bar, from_=0, to=60, width=4, textvariable=v["RESUME_DELAY"]).pack(side="left", padx=12)
        ttk.Label(bar, text="Steam client").pack(side="left")
        ttk.Combobox(bar, textvariable=v["STEAM_CLIENT"], values=("auto", "native", "flatpak"),
                     state="readonly", width=10).pack(side="left", padx=12)
        for key, label in [
            ("OPEN_STEAM_BIG_PICTURE", "Open Steam Big Picture"),
            ("START_STEAM", "Allow starting Steam when closed"),
        ]:
            checkbox(pane, label, v[key]).pack(anchor="w", pady=3)
        bar = row(pane)
        ttk.Label(bar, text="Plasma display action").pack(side="left")
        self.action = ttk.Combobox(bar, values=list(DISPLAY_ACTIONS), state="readonly", width=47)
        self.action.pack(side="left", padx=10)
        current = tuple(v[key].get() for key in DISPLAY_KEYS)
        self.action.set(next(name for name, flags in DISPLAY_ACTIONS.items() if flags == current))
        self.action.bind("<<ComboboxSelected>>", self.display_options)
        details = row(pane)
        self.refresh_panel = ttk.Frame(details)
        message(self.refresh_panel, REFRESH_NOTICE)
        button(self.refresh_panel, "Test screen refresh", self.test_refresh)
        self.mode_panel = ttk.Frame(details)
        message(self.mode_panel, config.WARNING, WARN)
        bar = row(self.mode_panel)
        self.screens = {}
        self.output = ttk.Combobox(bar, textvariable=v["KSCREEN_OUTPUT"], width=14)
        self.output.pack(side="left")
        self.output.bind("<<ComboboxSelected>>", self.fill_modes)
        self.temp = ttk.Combobox(bar, textvariable=v["KSCREEN_TEMP_MODE"], width=21)
        self.temp.pack(side="left", padx=8)
        button(bar, "Find displays", self.get_screens)
        guard = row(self.mode_panel)
        ttk.Label(guard, text="Only cycle from (optional)").pack(side="left")
        ttk.Entry(guard, textvariable=v["KSCREEN_RETURN_MODE"], width=21).pack(side="left", padx=8)
        message(self.mode_panel, "Choose an output and a temporary mode. The current mode will be restored automatically.")
        self.display_options()
        button(row(pane), "Save settings", self.save, True)

    def display_options(self, _event=None):
        for key, flag in zip(DISPLAY_KEYS, DISPLAY_ACTIONS[self.action.get()]):
            self.values[key].set(flag)
        self.mode_panel.pack_forget()
        self.refresh_panel.pack_forget()
        if self.values["REFRESH_DISPLAY_MODE"].get() == "1":
            self.mode_panel.pack(fill="x")
        elif self.values["REFRESH_DISPLAY_DPMS"].get() == "1":
            self.refresh_panel.pack(fill="x")

    def test_refresh(self):
        if messagebox.askyesno("Test screen refresh?", REFRESH_NOTICE, default="no", parent=self.root):
            self.run("Refreshing screens", lambda: command("display", "refresh", "--apply"),
                     lambda _: self.notice("Requested screen power on. Settings have not been changed."))

    def get_screens(self):
        def update(screens):
            if not screens:
                raise ValueError("No active outputs found.")
            self.screens = screens
            self.output.configure(values=list(screens))
            if self.output.get() not in screens:
                self.output.set(next(iter(screens)))
            self.fill_modes()
        self.run("Reading KScreen", display.snapshot, update)

    def fill_modes(self, _event=None):
        if self.output.get() not in self.screens:
            return
        current, modes = self.screens[self.output.get()]
        choices = [timing for timing in modes.values() if timing != modes[current]]
        self.temp.configure(values=choices)
        if self.temp.get() not in choices and choices:
            self.temp.set(choices[0])
        self.notice("Current mode: " + modes[current])

    def save(self):
        changes = {k: v.get() for k, v in self.values.items()}
        cycle = changes["REFRESH_DISPLAY_MODE"] == "1"
        if cycle and not messagebox.askyesno("Enable HDMI mode changes?", config.WARNING,
                                            default="no", parent=self.root):
            return

        def write():
            if cycle:
                config.validate(changes)
                display.cycle(changes["KSCREEN_OUTPUT"], changes["KSCREEN_TEMP_MODE"],
                              expected=changes["KSCREEN_RETURN_MODE"])
            config.save(changes, accept_risk=cycle)

        self.run("Saving settings", write, lambda _: self.notice("Saved. Changes take effect on the next resume."))

    def service_page(self):
        pane = self.page("Service")
        bar = row(pane)
        button(bar, "Status", lambda: self.service_action("status"), True)
        button(bar, "Enable at login", lambda: self.service_action("enable"))
        button(bar, "Disable", lambda: self.service_action("disable"))
        button(bar, "Run saved actions", lambda: self.service_action("resume"))
        message(pane, "Enabling starts the listener now and at login. Only the features you use need their optional tools.")
        self.logs = ScrolledText(pane, height=10, bg=PANEL, fg=INK, relief="flat", padx=10,
                                 pady=10, font=("monospace", 10), wrap="word")
        self.logs.pack(fill="both", expand=True)
        self.logs.configure(state="disabled")
        self.tabs.bind("<<NotebookTabChanged>>", self.tab_changed)

    def tab_changed(self, _event):
        if self.busy:
            return
        active = self.tabs.index("current")
        if active == 3:
            self.service_action("status")
        elif active == 4 and self.shortcut_wizard.step == 0:
            self.shortcut_wizard.check()

    def service_action(self, action):
        if action == "resume":
            try:
                values = config.load()
                if values["REFRESH_DISPLAY_DPMS"] == "1" and not messagebox.askyesno(
                        "Refresh all screens now?", REFRESH_NOTICE, default="no", parent=self.root):
                    return
                if values["REFRESH_DISPLAY_MODE"] == "1" and not messagebox.askyesno(
                        "Run display cycle now?", config.WARNING, default="no", parent=self.root):
                    return
            except (OSError, ValueError) as exc:
                messagebox.showerror("Settings", str(exc), parent=self.root)
                return

        def work():
            result = command(action)
            if action in ("enable", "disable"):
                return command("status")
            return result or "No resume actions enabled."

        def show(text):
            self.logs.configure(state="normal")
            self.logs.delete("1.0", "end")
            self.logs.insert("end", text)
            self.logs.configure(state="disabled")

        self.run("Working on " + action, work, show)


def launch(_args):
    try:
        root = tk.Tk()
        with ThreadPoolExecutor(max_workers=1) as worker:
            try:
                App(root, worker)
            except (ValueError, OSError) as exc:
                messagebox.showerror(APP_NAME, str(exc), parent=root)
                return 1
            root.mainloop()
    except tk.TclError as exc:
        raise RuntimeError(f"Cannot open the desktop app. Check Tk and your display session. {exc}") from exc
    return 0
