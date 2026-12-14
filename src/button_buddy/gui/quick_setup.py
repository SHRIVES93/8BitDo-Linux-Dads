"""Guided Home setup with device discovery, USB wake and optional TV controls."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from .. import bluetooth, config, quicksetup
from .commands import command
from .components import CYAN, INK, MINT, PANEL, WARN, ScrollablePage, button, checkbox, message, row, table
from .settings import DISPLAY_ACTIONS, DISPLAY_KEYS
from .shortcut_wizard import ShortcutWizard
from .usb_wake import KINDS, WakeControls, manageable, policy_label, setup_problem, setup_target, wake_label


STEPS = ("Devices", "USB wake", "TV & Steam", "Test & finish")


class QuickSetup:
    def __init__(self, app):
        self.app = app
        self.plan = None
        self.ports = []
        self.devices = {}
        self.wake_failure = ""
        self.step = 0
        self.finished = False
        self.shortcut_setup = None
        self.pane = ttk.Frame(app.home)
        header = row(self.pane)
        self.portrait = ttk.Label(header, image=self.app.poses["setup"])
        self.portrait.pack(side="left", padx=(0, 12))
        self.welcome = ttk.Label(header, text="Let’s set up your controllers.",
                                 font=("sans", 15, "bold"), foreground="#fff1d6")
        self.welcome.pack(side="left")
        self.progress = ttk.Label(self.pane, foreground=CYAN, wraplength=640)
        self.progress.pack(fill="x", pady=(0, 5))
        self.progress.bind("<Configure>", lambda event: self.progress.configure(wraplength=max(160, event.width - 4)))
        navigation = ttk.Frame(self.pane)
        navigation.pack(side="bottom", fill="x", pady=(8, 0))
        self.back = button(navigation, "Back", lambda: self.go(self.step - 1))
        self.next = button(navigation, "Choose an adapter above", self.forward, True)
        self.skip_wake = button(navigation, "Skip USB wake", self.skip_usb_wake)
        self.skip = ttk.Button(navigation, text="Customize", command=lambda: app.open_settings("USB & receiver"))
        self.skip.pack(side="right")
        self.content = ScrollablePage(self.pane)
        self.content.pack(fill="both", expand=True)
        self.device_page = ttk.Frame(self.content.content)
        self.tv_page = ttk.Frame(self.content.content)
        self.test_page = ttk.Frame(self.content.content)
        self._devices_page()
        self._tv_page()
        self._test_page()
        self.go(0, check=False)

    def _devices_page(self):
        message(self.device_page, "Plug in your receivers and turn on your controllers. Select the adapter or receiver "
                "your controller uses, then choose the highlighted button below to enable USB wake and remember it "
                "after restart. Selecting a row only shows its details.")
        bar = row(self.device_page)
        self.device_retry = button(bar, "Refresh devices", self.scan_devices, True)
        self.all_usb = tk.StringVar(value="0")
        self.other_usb = checkbox(bar, "Show other USB devices too", self.all_usb)
        self.other_usb.configure(command=self.scan_devices)
        self.other_usb.pack(side="left")
        self.device_table = table(row(self.device_page), [("name", "Device", 190), ("kind", "Connection", 140),
                                  ("port", "Port / adapter", 100), ("wake", "USB wake", 100),
                                  ("saved", "Preference", 125)], 5)
        self.device_table.bind("<<TreeviewSelect>>", self.select_device)
        self.device_info = ttk.Label(self.device_page, wraplength=650, justify="left", foreground=CYAN)
        self.device_info.pack(fill="x", pady=6)
        self.device_info.bind("<Configure>", lambda event: self.device_info.configure(wraplength=max(160, event.width - 4)))
        self.wake = WakeControls(self.app, self.device_page, self.scan_devices, guided=True)
        self.device_status = ttk.Label(self.device_page, wraplength=650, justify="left", foreground=MINT)
        self.device_status.pack(fill="x", pady=5)
        self.device_status.bind("<Configure>", lambda event: self.device_status.configure(wraplength=max(160, event.width - 4)))

    def _tv_page(self):
        self.wake_summary = ttk.Label(self.tv_page, foreground=MINT, wraplength=650, justify="left")
        self.wake_summary.pack(fill="x", pady=5)
        self.wake_summary.bind("<Configure>", lambda event: self.wake_summary.configure(wraplength=max(160, event.width - 4)))
        message(self.tv_page, "Optional: set up TV refresh for an 8BitDo USB receiver and Steam after resume. "
                "These controls are separate from USB wake. You can skip this step and keep your existing setup.")
        devices = row(self.tv_page)
        ttk.Label(devices, text="TV controller", foreground=CYAN).pack(side="left", padx=(0, 10))
        self.choice = ttk.Combobox(devices, width=28, state="readonly")
        self.choice.pack(side="left", padx=(0, 10))
        self.choice.bind("<<ComboboxSelected>>", lambda _: self.check_tv())
        self.retry = button(devices, "Check again", self.check_tv)
        self.report = ScrolledText(self.tv_page, height=8, width=50, bg=PANEL, fg=INK,
                                   font=("sans", 11), relief="flat", padx=12, pady=10,
                                   wrap="word", state="disabled")
        self.report.pack(fill="both", expand=True)
        self.submit = button(row(self.tv_page), "Apply TV & Steam setup", self.apply, True)
        self.submit.state(["disabled"])
        self.hint = ttk.Label(self.tv_page, text="Check the proposed changes before applying.",
                             wraplength=650, foreground=MINT, justify="left")
        self.hint.pack(fill="x", pady=5)
        self.hint.bind("<Configure>", lambda event: self.hint.configure(wraplength=max(160, event.width - 4)))
        self.shortcut_button = button(row(self.tv_page), "Optional Xbox + X shortcut", self.toggle_shortcut)
        self.shortcut_pane = ttk.Frame(self.tv_page)

    def _test_page(self):
        message(self.test_page, "Your selected settings are applied individually as you go. Finishing this guide "
                "does not run another installation or mark the hardware as tested.")
        message(self.test_page, "Save your work and keep a keyboard or power button available. USB wake also depends "
                "on your controller, USB path and BIOS/UEFI settings. A receiver light or an enabled flag cannot prove "
                "that the PC woke up.", WARN)
        bar = row(self.test_page)
        button(bar, "Try suspend", self.app.try_suspend, True)
        self.play = button(bar, "Launch Steam Big Picture", self.launch)
        message(self.test_page, "After suspending, turn on the controller and let it reconnect. Use its wake control "
                "if it has one. After the PC wakes, test the configured TV trigger or Xbox + X shortcut separately.")
        message(self.test_page, "Check these outcomes separately:", INK)
        for text in ("The PC resumed from suspend.", "The controller works in Steam.",
                     "The TV picture returned.", "Sound returned through the expected output."):
            message(self.test_page, "• " + text, INK)
        self.test_summary = ttk.Label(self.test_page, wraplength=650, justify="left", foreground=CYAN)
        self.test_summary.pack(fill="x", pady=8)
        self.test_summary.bind("<Configure>", lambda event: self.test_summary.configure(wraplength=max(160, event.width - 4)))

    def navigation(self):
        self.progress.configure(text=f"Step {self.step + 1} of {len(STEPS)} · {STEPS[self.step]}")
        self.back.state(["disabled" if self.step == 0 or self.app.busy else "!disabled"])
        labels = ("Choose an adapter above", "Choose an adapter above", "Continue to testing", "Finish setup")
        label = "Review devices" if self.finished else labels[self.step]
        ready = True
        if self.step < 2:
            device = self.wake.device
            ready = manageable(device)
            if ready:
                state = device.get("wake_policy", {}).get("state", device.get("wakeup"))
                label = "Use this adapter and save wake" if state == "enabled" else "Use this adapter and enable wake"
            elif device:
                label = "USB wake needs attention"
            self.skip_wake.pack(side="left", padx=(0, 8))
        else:
            self.skip_wake.pack_forget()
        if self.step == 2 and (not self.plan or not self.plan.ready):
            label = "Skip TV setup & continue"
        self.next.configure(text=label)
        self.next.state(["disabled" if self.app.busy or not ready else "!disabled"])
        self.skip_wake.state(["disabled" if self.app.busy else "!disabled"])
        self.skip.state(["disabled" if self.app.busy else "!disabled"])
        for control in (self.device_retry, self.other_usb, self.device_table):
            control.state(["disabled" if self.app.busy else "!disabled"])

    def go(self, step, check=True):
        if self.app.busy or not 0 <= step < len(STEPS):
            return
        self.step = step
        self.finished = False
        for page in (self.device_page, self.tv_page, self.test_page):
            page.pack_forget()
        page = self.device_page if step < 2 else self.tv_page if step == 2 else self.test_page
        page.pack(fill="both", expand=True)
        if step < 2:
            self.wake.pane.pack(fill="x", before=self.device_status)
        else:
            self.wake.pane.pack_forget()
        self.welcome.configure(text=("Choose the adapter for your controller.", "Let’s enable USB wake for this adapter.",
                                     "Set up your TV controls.", "Ready for a real-world test.")[step])
        self.portrait.configure(image=self.app.poses["setup" if step < 3 else "inspect"])
        self.content.canvas.yview_moveto(0)
        self.navigation()
        if step == 3:
            self.show_test_summary()
        if check:
            self.check()

    def forward(self):
        if self.app.busy:
            return
        if self.finished:
            self.go(0)
        elif self.step < 2:
            device = self.wake.device
            if not manageable(device):
                self.device_info.configure(text="Choose a controller's USB adapter above. "
                                           "If wake is unavailable, review its message or choose Skip USB wake.")
                return
            target = setup_target(device)
            self.go(1, check=False)
            self.wake.enable_setup(lambda error, text: self.scan_devices(text, setup=target, action_error=error))
            self.navigation()
        elif self.step < 3:
            self.go(self.step + 1)
        else:
            self.finished = True
            self.welcome.configure(text="Setup guide complete.")
            self.test_summary.configure(text="Your choices are unchanged. Physical wake, TV recovery, audio and controller "
                                        "input still need your test results. You can review any step again.")
            self.navigation()

    def skip_usb_wake(self):
        if self.app.busy:
            return
        text = "USB wake setup skipped. Skipping makes no further changes; this step has not verified the wake settings."
        if self.wake_failure:
            text += "\nLast wake setup attempt: " + self.wake_failure
        self.wake_summary.configure(text=text, foreground=WARN if self.wake_failure else CYAN)
        self.go(2)

    def check(self):
        if self.app.busy:
            self.app.root.bell()
            return
        if self.step == 2:
            self.check_tv()
        else:
            self.scan_devices()

    def scan_devices(self, notice=None, *, setup=None, action_error=None):
        if self.app.busy:
            return
        flags = ("--all",) if self.all_usb.get() == "1" else ()

        def work():
            problems = []
            try:
                devices = command("devices", *flags, "--json", as_json=True)
            except quicksetup.ERRORS as exc:
                devices = None
                problems.append(f"USB devices could not be read: {exc}")
            try:
                controllers = bluetooth.connected_controllers()
            except quicksetup.ERRORS as exc:
                controllers = []
                problems.append(f"Bluetooth controller list unavailable: {exc}")
            return devices, controllers, problems

        def done(result):
            devices, controllers, problems = result
            previous = self.device_table.selection()
            prior = self.devices.get(previous[0]) if previous else None
            observed = devices or []
            self.devices = {device["port"]: device for device in observed}
            self.device_table.delete(*self.device_table.get_children())
            for device in observed:
                self.device_table.insert("", "end", iid=device["port"], values=(device["name"] or "USB device",
                                         KINDS.get(device.get("kind"), "USB device"), device["port"],
                                         wake_label(device["wakeup"]), policy_label(device)))
            for device in controllers:
                key = "bluetooth:" + device["adapter"] + ":" + device["address"]
                self.devices[key] = {**device, "kind": "bluetooth-controller"}
                self.device_table.insert("", "end", iid=key, values=(device["name"], "Bluetooth controller",
                                         device["adapter"], "Use adapter", "Read only"))
            self.app.zoom.fit_columns(self.device_table)
            selected = None
            if setup:
                selected_device = self.devices.get(setup["port"])
                if selected_device and selected_device["id"] == setup["id"]:
                    selected = setup["port"]
            elif prior and previous[0] in self.devices:
                current = self.devices[previous[0]]
                if current.get("id") == prior.get("id"):
                    selected = previous[0]
            if selected:
                self.device_table.selection_set(selected)
                self.select_device()
            else:
                self.wake.show(None)
                self.device_info.configure(text="Select the adapter or receiver your controller uses from the list above."
                                           if self.devices else
                                           "No connected controllers or receivers identified. Check the cable and "
                                           "controller mode, or show other USB devices to find an unidentified receiver.")
            verified = False
            update = notice
            if setup:
                failure = action_error or setup_problem(devices, setup)
                verified = not failure
                update = (f"Wake setup incomplete for USB {setup['port']}. {failure}" if failure else
                          f"USB wake is enabled and saved for {setup['name']} on {setup['port']}. "
                          "The selected external hub settings were checked. Physical wake still needs a test.")
                self.wake_failure = update if failure else ""
                self.wake.result.configure(text=update, foreground=MINT if verified else WARN)
            self.device_status.configure(text="\n".join(filter(None, (update, *problems))) or
                                         f"Found {len(observed)} USB devices and {len(controllers)} connected Bluetooth controllers.",
                                         foreground=WARN if problems or (setup and not verified) else MINT)
            summary = update or ("Device list incomplete. Refresh devices to try again." if problems else
                                 "Device list refreshed. Choose the adapter your controller uses.")
            if update and problems:
                summary += " Some device details could not be refreshed."
            self.app.notice(summary)
            self.app.usb_data = {}
            self.show_test_summary()
            self.navigation()
            if verified:
                self.wake_summary.configure(text=update, foreground=MINT)
                self.go(2)

        self.app.run("Reading connected devices", work, done)
        self.navigation()

    def select_device(self, _event=None):
        if self.app.busy:
            return
        selected = self.device_table.selection()
        device = self.devices.get(selected[0]) if selected else None
        if not device:
            self.wake.show(None)
            self.navigation()
            return
        if device.get("kind") == "bluetooth-controller":
            adapter = self.devices.get(device.get("usb_port"))
            if adapter and adapter.get("kind") == "bluetooth" and adapter["id"] == device.get("usb_id"):
                self.wake.show(adapter)
                self.device_info.configure(text=f"{device['name']} uses {device['adapter']}, the USB Bluetooth adapter "
                                           f"on {adapter['port']}. The action below sets wake for that adapter and all "
                                           "Bluetooth devices using it.")
            else:
                self.wake.show(None)
                self.device_info.configure(text=f"{device['name']} is connected through {device['adapter']}, but its USB "
                                           "adapter could not be matched. Refresh devices after checking the adapter. "
                                           "A built-in radio without a USB connection cannot be configured here. "
                                           "Choose a known USB adapter or Skip USB wake to continue.")
        else:
            self.wake.show(device)
            inputs = ", ".join(device.get("gamepads", ())) or "No gamepad input yet"
            self.device_info.configure(text=f"Selected: {device.get('name') or 'USB device'} · {device['id']} "
                                       f"on USB {device['port']} · {inputs}.")
        self.navigation()

    def show_test_summary(self):
        states = [f"{device.get('name') or 'USB device'} ({device['port']}): USB wake "
                  f"{wake_label(device['wakeup']).lower()}, {policy_label(device).lower()}"
                  for device in self.devices.values() if device.get("kind") != "bluetooth-controller"]
        if self.wake_failure:
            states.insert(0, "Last wake setup attempt: " + self.wake_failure)
        self.test_summary.configure(text="\n".join(states) or "No USB wake settings were read. You can still finish the guide.")

    def toggle_shortcut(self):
        if self.app.busy:
            return
        if self.shortcut_pane.winfo_ismapped():
            self.shortcut_pane.pack_forget()
            self.shortcut_button.configure(text="Optional Xbox + X shortcut")
            return
        if self.shortcut_setup is None:
            self.shortcut_setup = ShortcutWizard(self.app, self.shortcut_pane)
            self.app.zoom.collect(self.shortcut_pane)
            self.app.zoom.set_percent(self.app.zoom.percent)
        self.shortcut_pane.pack(fill="x", pady=8)
        self.shortcut_button.configure(text="Hide shortcut setup")
        self.shortcut_setup.check()

    def launch(self):
        self.app.run("Opening Big Picture", lambda: command("play"),
                     lambda _: self.app.notice("Big Picture requested. Enjoy those 37 minutes."))

    def _text(self, text):
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("1.0", text)
        self.report.configure(state="disabled")

    def _run(self, label, work, done):
        self.portrait.configure(image=self.app.poses["coffee"])
        self.plan = None
        self.submit.state(["disabled"])
        self.choice.state(["disabled"])
        self.hint.configure(text=label + "…", foreground=CYAN)

        def wrapped():
            try:
                return work()
            except quicksetup.ERRORS as exc:
                return str(exc)

        def finished(result):
            self.choice.state(["!disabled", "readonly"])
            self.navigation()
            if isinstance(result, str):
                self.portrait.configure(image=self.app.poses["inspect"])
                self._text(result)
                self.hint.configure(text="Check again before retrying.", foreground=WARN)
                self.app.notice("TV setup incomplete. Installed packages and drivers may remain.")
                return
            done(result)

        self.app.run(label, wrapped, finished)

    def check_tv(self):
        if self.app.busy:
            self.app.root.bell()
            return
        index = self.choice.current()
        port = self.ports[index] if 0 <= index < len(self.ports) else ""
        if not port:
            selection = self.device_table.selection()
            device = self.devices.get(selection[0], {}) if selection else {}
            if device.get("id", "").startswith("2dc8:"):
                port = device["port"]
        self._run("Checking TV & Steam setup", lambda: quicksetup.check(port), self.show)

    def show(self, plan):
        self.plan = plan
        self.portrait.configure(image=self.app.poses["inspect" if plan.blockers else "setup"])
        self.ports = [port for port, _ in plan.choices]
        self.choice.configure(values=[f"{identity}   ·   {port}" for port, identity in plan.choices])
        if plan.port in self.ports:
            self.choice.current(self.ports.index(plan.port))
        else:
            self.choice.set("Choose an 8BitDo receiver" if self.ports else "No 8BitDo receiver detected")
        if plan.actions and not plan.blockers:
            self._text("\n".join(["Proposed changes", *plan.actions, "", "Checks", *plan.checks]))
        else:
            self._text("\n".join([*plan.blockers, "", *plan.checks]) if plan.blockers else plan.summary())
        self.submit.state(["disabled"])
        if plan.blockers:
            self.hint.configure(text="Resolve the items above and check again, or skip this optional step.", foreground=WARN)
        elif plan.ready:
            self.hint.configure(text="TV setup is configured. Continue to test it on your hardware.", foreground=MINT)
        else:
            self.hint.configure(text="Review the changes above. Linux may ask for your password.", foreground=CYAN)
            self.submit.state(["!disabled"])
        self.navigation()

    def apply(self):
        plan = self.plan
        if self.app.busy or not plan or plan.blockers or plan.ready:
            return

        def done(result):
            self.show(result)
            pending = {key: value.get() for key, value in self.app.values.items()
                       if key not in plan.changes and value.get() != self.app.loaded_settings[key]}
            if any(key in pending for key in DISPLAY_KEYS):
                pending.update({key: self.app.values[key].get() for key in DISPLAY_KEYS if key not in plan.changes})
            self.app.set_settings(*config.snapshot())
            for key, value in pending.items():
                self.app.values[key].set(value)
            flags = tuple(self.app.values[key].get() for key in DISPLAY_KEYS)
            self.app.action.set(next(name for name, options in DISPLAY_ACTIONS.items() if options == flags))
            self.app.display_options()
            self.app.notice("TV setup configured. " + result.instruction)

        self._run("Applying and verifying TV setup", lambda: quicksetup.apply(plan), done)
