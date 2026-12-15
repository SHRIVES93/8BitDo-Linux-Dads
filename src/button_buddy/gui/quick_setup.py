"""Guided Home setup with device discovery, USB wake and optional TV controls."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from .. import bluetooth, config, quicksetup
from .commands import command
from .components import CYAN, INK, MINT, PANEL, WARN, ScrollablePage, button, checkbox, message, row, table
from .settings import DISPLAY_ACTIONS, DISPLAY_KEYS
from .setup_outcomes import SetupOutcomes
from .shortcut_wizard import ShortcutWizard
from .usb_wake import KINDS, WakeControls, manageable, policy_label, setup_problem, setup_target, wake_label


STEPS = ("Connect", "USB wake", "TV & Steam", "Test & finish")


def target_key(target):
    """Keep the original choice distinct from its shared USB adapter."""
    if target is None:
        return None
    kind = target.get("kind")
    connection = kind if kind in ("bluetooth", "bluetooth-controller") else "usb"
    return (target["key"], connection, *(target.get(key) for key in ("port", "id", "adapter", "hubs")))


class QuickSetup:
    def __init__(self, app, parent=None, *, on_target=None, on_home=None, on_back=None, on_open=None):
        self.app = app
        self.on_target, self.on_home, self.on_back, self.on_open = on_target, on_home, on_back, on_open
        self.plan = None
        self.target = None
        self.target_connected = False
        self.observed_wake = None
        self.observed_tv = None
        self.devices = {}
        self.wake_failure = ""
        self.step = 0
        self.finished = False
        self.shortcut_setup = None
        self.pane = ttk.Frame(parent if parent is not None else app.home)
        header = row(self.pane)
        self.portrait = ttk.Label(header, image=self.app.poses["setup"])
        self.portrait.pack(side="left", padx=(0, 12))
        self.welcome = ttk.Label(header, text="Let’s set up your controllers.",
                                 font=("sans", 15, "bold"), foreground="#fff1d6")
        self.welcome.pack(side="left")
        self.progress = ttk.Label(self.pane, foreground=CYAN, width=1, anchor="w", wraplength=640)
        self.progress.pack(fill="x", pady=(0, 5))
        self.progress.bind("<Configure>", lambda event: self.progress.configure(wraplength=max(160, event.width - 4)))
        navigation = ttk.Frame(self.pane)
        navigation.pack(side="bottom", fill="x", pady=(8, 0))
        self.back = button(navigation, "Back", self.go_back)
        self.next = button(navigation, "Choose an adapter above", self.forward, True)
        self.skip_wake = button(navigation, "Skip USB wake", self.skip_usb_wake)
        self.skip = ttk.Button(navigation, text="Customize", command=lambda: app.open_settings("USB & receiver"))
        self.skip.pack(side="right")
        self.home_button = button(navigation, "Save for later", self.return_home) if on_home else None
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
        message(self.device_page, "Set up and test on the TV or monitor you’ll play on. Over Remote Desktop "
                "(RDP) or SSH, PudgyPad may see the receiver but lack permission to read your button presses.")
        message(self.device_page, "Plug in your receiver or cable, turn on the controller and choose its connection below. "
                "Selecting a device makes no hardware changes.")
        self.device_cards = ttk.Frame(self.device_page)
        self.device_cards.pack(fill="x")
        bar = row(self.device_page)
        self.device_retry = button(bar, "Refresh devices", self.scan_devices, True)
        self.all_usb = tk.StringVar(value="0")
        self.other_usb = checkbox(bar, "Show other USB devices too", self.all_usb)
        self.other_usb.configure(command=self.scan_devices)
        self.details_button = button(bar, "Show device details", self.toggle_details)
        self.details_area = ttk.Frame(self.device_page)
        self.device_table = table(row(self.details_area), [("name", "Device", 190), ("kind", "Connection", 140),
                                  ("port", "Port / adapter", 100), ("wake", "USB wake", 100),
                                  ("saved", "Preference", 125)], 5)
        self.device_table.bind("<<TreeviewSelect>>", self.select_device)
        self.device_info = ttk.Label(self.device_page, width=1, anchor="w", wraplength=650,
                                     justify="left", foreground=CYAN)
        self.device_info.pack(fill="x", pady=6)
        self.device_info.bind("<Configure>", lambda event: self.device_info.configure(wraplength=max(160, event.width - 4)))
        self.wake = WakeControls(self.app, self.device_page, self.scan_devices, guided=True)
        self.device_status = ttk.Label(self.device_page, width=1, anchor="w", wraplength=650,
                                       justify="left", foreground=MINT)
        self.device_status.pack(fill="x", pady=5)
        self.device_status.bind("<Configure>", lambda event: self.device_status.configure(wraplength=max(160, event.width - 4)))

    def _tv_page(self):
        self.wake_summary = ttk.Label(self.tv_page, foreground=MINT, width=1, anchor="w",
                                      wraplength=650, justify="left")
        self.wake_summary.pack(fill="x", pady=5)
        self.wake_summary.bind("<Configure>", lambda event: self.wake_summary.configure(wraplength=max(160, event.width - 4)))
        message(self.tv_page, "PudgyPad checks TV refresh and Steam setup for the device you chose. "
                "Review the changes below, then apply them here. This optional step keeps your existing "
                "preferences where possible; you can also skip it.")
        self.tv_device = ttk.Label(self.tv_page, foreground=CYAN, width=1, anchor="w",
                                   wraplength=650, justify="left")
        self.tv_device.pack(fill="x", pady=5)
        self.tv_device.bind("<Configure>", lambda event: self.tv_device.configure(wraplength=max(160, event.width - 4)))
        devices = row(self.tv_page)
        self.retry = button(devices, "Check again", self.check_tv)
        self.change_device = button(devices, "Choose a different device", lambda: self.go(0))
        self.report_area = ttk.Frame(self.tv_page)
        self.report = ScrolledText(self.report_area, height=8, width=50, bg=PANEL, fg=INK,
                                   font=("sans", 11), relief="flat", padx=12, pady=10,
                                   wrap="word", state="disabled")
        self.report.pack(fill="both", expand=True)
        self.plan_summary = ttk.Label(self.tv_page, width=1, anchor="w", wraplength=650,
                                      justify="left", foreground=INK)
        self.plan_summary.pack(fill="x", pady=10)
        self.plan_summary.bind("<Configure>", lambda e: self.plan_summary.configure(wraplength=max(160, e.width - 4)))
        self.technical_button = button(row(self.tv_page), "Show technical details", self.toggle_technical)
        self.submit = button(row(self.tv_page), "Apply recommended setup", self.apply, True)
        self.submit.state(["disabled"])
        self.hint = ttk.Label(self.tv_page, text="Check the proposed changes before applying.",
                             width=1, anchor="w", wraplength=650, foreground=MINT, justify="left")
        self.hint.pack(fill="x", pady=5)
        self.hint.bind("<Configure>", lambda event: self.hint.configure(wraplength=max(160, event.width - 4)))
        self.shortcut_button = button(row(self.tv_page), "Optional Xbox/Guide/Home + X shortcut", self.toggle_shortcut)
        self.shortcut_pane = ttk.Frame(self.tv_page)

    def _test_page(self):
        self.outcomes = SetupOutcomes(self, self.test_page)
        self.test_summary = self.outcomes.summary
        self.play = self.outcomes.play

    def navigation(self):
        self.progress.configure(text=f"Step {self.step + 1} of {len(STEPS)} · {STEPS[self.step]}")
        self.back.state(["disabled" if self.app.busy or (self.step == 0 and not getattr(self, "on_back", None)) else "!disabled"])
        labels = ("Choose an adapter above", "Choose an adapter above", "Continue to testing", "Finish setup")
        label = "Your controllers" if self.finished and getattr(self, "on_home", None) else "Review devices" if self.finished else labels[self.step]
        ready = True
        if self.step == 0:
            ready = bool(self.target_connected and self.target)
            label = "Use this device" if ready else "Choose a device above"
            self.skip_wake.pack_forget()
        elif self.step == 1:
            device = self.wake.device
            ready = self.target_connected and manageable(device)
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
        for control in (self.device_retry, self.other_usb, self.device_table, self.retry, self.change_device):
            control.state(["disabled" if self.app.busy else "!disabled"])
        if getattr(self, "home_button", None):
            self.home_button.state(["disabled" if self.app.busy else "!disabled"])
        if hasattr(self, "device_cards"):
            for card in self.device_cards.winfo_children():
                card.state(["disabled" if self.app.busy else "!disabled"])

    def go_back(self):
        if self.app.busy:
            return
        if self.step == 0 and self.on_back:
            self.on_back()
        else:
            self.go(self.step - 1)

    def return_home(self):
        if not self.app.busy and self.on_home:
            self.on_home()

    def reset_selection(self):
        self.target = None
        self.target_connected = False
        self.observed_wake = self.observed_tv = None
        self.wake_failure = ""
        self.device_table.selection_remove(*self.device_table.selection())
        self.wake.show(None)
        self._invalidate_plan()
        self.outcomes.reset(None)
        self.wake_summary.configure(text="USB wake has not been verified for this selection.", foreground=CYAN)

    def toggle_details(self):
        if self.app.busy:
            return
        visible = bool(self.details_area.winfo_manager())
        if visible:
            self.details_area.pack_forget()
            self.other_usb.pack_forget()
        else:
            self.details_area.pack(fill="both", expand=True, before=self.device_info)
            self.other_usb.pack(side="left")
        self.details_button.configure(text="Show device details" if visible else "Hide device details")

    def toggle_technical(self):
        if self.app.busy:
            return
        visible = bool(self.report_area.winfo_manager())
        if visible:
            self.report_area.pack_forget()
        else:
            self.report_area.pack(fill="both", expand=True, before=self.hint)
        self.technical_button.configure(text="Show technical details" if visible else "Hide technical details")

    def render_devices(self):
        if not hasattr(self, "device_cards"):
            return
        for child in self.device_cards.winfo_children():
            child.destroy()
        for key, device in self.devices.items():
            chosen = self.target_connected and self.target and self.target["key"] == key
            location = device.get("adapter", "") if device.get("kind") == "bluetooth-controller" else "USB " + device["port"]
            title = ("Selected · " if chosen else "") + (device.get("name") or "USB device")
            control = ttk.Button(self.device_cards, text=f"{title}\n{KINDS.get(device.get('kind'), 'Bluetooth controller')} · {location}",
                                 command=lambda key=key: self.choose_device(key),
                                 style="Selected.Card.TButton" if chosen else "Card.TButton")
            control.pack(fill="x", pady=(0, 8))
        self.app.zoom.collect(self.device_cards)

    def choose_device(self, key):
        if self.app.busy or key not in self.devices:
            return
        self.device_table.selection_set(key)
        self.select_device()

    def go(self, step, check=True):
        if self.app.busy or not 0 <= step < len(STEPS):
            return
        if getattr(self, "on_open", None):
            self.on_open()
        self.step = step
        self.finished = False
        for page in (self.device_page, self.tv_page, self.test_page):
            page.pack_forget()
        page = self.device_page if step < 2 else self.tv_page if step == 2 else self.test_page
        page.pack(fill="both", expand=True)
        if step == 1:
            self.wake.pane.pack(fill="x", before=self.device_status)
        else:
            self.wake.pane.pack_forget()
        self.welcome.configure(text=("Connect your controller.", "Let’s enable USB wake for this adapter.",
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
            if getattr(self, "on_home", None):
                self.on_home()
            else:
                self.go(0)
        elif self.step == 0:
            if not self.target or not self.target_connected:
                return
            if getattr(self, "on_target", None) and not self.on_target(self.target):
                return
            self.go(1, check=False)
        elif self.step == 1:
            device = self.wake.device
            if not self.target_connected or not manageable(device):
                self.device_info.configure(text="Choose a controller's USB adapter above. "
                                           "If wake is unavailable, review its message or choose Skip USB wake.")
                return
            if getattr(self, "on_target", None) and not self.on_target(self.target):
                return
            target = setup_target(device)
            selection = dict(self.target)
            self.outcomes.reset(self.target)
            self.go(1, check=False)
            self.wake.enable_setup(lambda error, text: self.scan_devices(
                text, setup=target, action_error=error, selection=selection))
            self.navigation()
        elif self.step < 3:
            self.go(self.step + 1)
        else:
            self.finished = True
            self.welcome.configure(text="Setup guide complete.")
            self.outcomes.finish()
            self.navigation()

    def skip_usb_wake(self):
        if self.app.busy:
            return
        if self.target_connected and self.target and getattr(self, "on_target", None) and not self.on_target(self.target):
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

    def start_with_device(self, port, identity):
        """Bring an explicit Customize selection into Home after a fresh read."""
        if self.app.busy:
            return
        if getattr(self, "on_open", None):
            self.on_open(clear=True)
        self.app.hub.select(self.app.home)
        # Customize can explicitly select an otherwise unclassified receiver.
        self.all_usb.set("1")
        self.go(0, check=False)
        self.scan_devices(requested=(port, identity))

    def _adapter(self, device):
        if device.get("kind") != "bluetooth-controller":
            return device
        adapter = self.devices.get(device.get("usb_port"))
        if adapter and adapter.get("kind") == "bluetooth" and adapter["id"] == device.get("usb_id"):
            return adapter
        return None

    def _selection_target(self, key):
        device = self.devices.get(key)
        if device is None:
            return None
        adapter = self._adapter(device)
        is_bluetooth = device.get("kind") == "bluetooth-controller"
        return {"key": key, "name": device.get("name") or "USB device", "kind": device.get("kind", "usb"),
                "port": device.get("usb_port", "") if is_bluetooth else device["port"],
                "id": device.get("usb_id", "") if is_bluetooth else device["id"],
                "adapter": device.get("adapter", ""),
                "hubs": setup_target(adapter)["hubs"] if adapter else ()}

    def _invalidate_plan(self):
        self.plan = None
        self.observed_tv = None
        self.submit.state(["disabled"])

    def _remember_target(self, target, adapter):
        policy = adapter.get("wake_policy", {}) if adapter else {}
        observed = ((adapter.get("wakeup"), *(policy.get(key) for key in (
            "state", "managed", "managed_identity", "saved_state", "persistent", "include_parents", "reason")),
            tuple((hub.get("kind"), hub.get("port"), hub.get("id"), hub.get("wakeup"), hub.get("editable"))
                  for hub in policy.get("parents", adapter.get("parents", ())))) if adapter else None)
        changed = target_key(target) != target_key(self.target)
        reset = changed or not self.target_connected or observed != self.observed_wake
        self.target = target
        self.target_connected = True
        self.observed_wake = observed
        if reset:
            self._invalidate_plan()
            self.outcomes.reset(target)
        if changed:
            self.wake_failure = ""
            self.wake_summary.configure(text="USB wake has not been verified for this selection.", foreground=CYAN)

    def _missing_target(self):
        was_connected = self.target_connected
        self.target_connected = False
        self.observed_wake = None
        if was_connected:
            self._invalidate_plan()
            self.outcomes.reset(self.target)
        self.wake.show(None)

    def scan_devices(self, notice=None, *, setup=None, action_error=None, selection=None, requested=None):
        if self.app.busy:
            return
        flags = ("--all",) if self.all_usb.get() == "1" else ()
        expected = dict(selection or self.target) if selection or self.target else None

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
            if requested:
                current = self.devices.get(requested[0])
                if current and current.get("id") == requested[1]:
                    selected = requested[0]
                else:
                    self._invalidate_plan()
                    self.target = None
                    self.target_connected = False
                    self.outcomes.reset(None)
                    problems.append("The device chosen in Customize is no longer on that USB port. "
                                    "Choose the connected device you want to set up.")
            elif expected and target_key(self._selection_target(expected["key"])) == target_key(expected):
                selected = expected["key"]
            if selected:
                self.device_table.selection_set(selected)
                self.select_device()
            else:
                self._missing_target()
                text = ("The selected device or USB path is no longer available. Reconnect it and refresh, "
                        "or explicitly choose another device above." if self.target else
                        "Select the adapter or receiver your controller uses from the list above." if self.devices else
                        "No connected controllers or receivers identified. Check the cable and controller mode, "
                        "or show other USB devices to find an unidentified receiver.")
                self.device_info.configure(text=text)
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
            self.render_devices()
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
            self._missing_target()
            self.navigation()
            return
        adapter = self._adapter(device)
        self._remember_target(self._selection_target(selected[0]), adapter)
        if device.get("kind") == "bluetooth-controller":
            if adapter:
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
        self.render_devices()
        self.navigation()

    def show_test_summary(self):
        self.outcomes.refresh()

    def toggle_shortcut(self):
        if self.app.busy:
            return
        if self.shortcut_pane.winfo_ismapped():
            self.shortcut_pane.pack_forget()
            self.shortcut_button.configure(text="Optional Xbox/Guide/Home + X shortcut")
            return
        if self.shortcut_setup is None:
            self.shortcut_setup = ShortcutWizard(self.app, self.shortcut_pane)
            self.app.zoom.collect(self.shortcut_pane)
            self.app.zoom.set_percent(self.app.zoom.percent)
        self.shortcut_pane.pack(fill="x", pady=8)
        self.shortcut_button.configure(text="Hide shortcut setup")
        self.shortcut_setup.check()

    def launch(self):
        if self.app.busy:
            return False
        self.app.run("Opening Big Picture", lambda: command("play"),
                     lambda _: self.app.notice("Big Picture requested. Enjoy those 37 minutes."))
        return True

    def _text(self, text):
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("1.0", text)
        self.report.configure(state="disabled")
        if hasattr(self, "plan_summary"):
            self.plan_summary.configure(text=text)

    def _run(self, label, work, done):
        expected = target_key(self.target)
        self.portrait.configure(image=self.app.poses["coffee"])
        self.plan = None
        self.submit.state(["disabled"])
        self.hint.configure(text=label + "…", foreground=CYAN)

        def wrapped():
            try:
                return work()
            except quicksetup.ERRORS as exc:
                return str(exc)

        def finished(result):
            self.navigation()
            if target_key(self.target) != expected or not self.target_connected:
                self._invalidate_plan()
                self.hint.configure(text="The selected device changed. Check again before applying.", foreground=WARN)
                return
            if isinstance(result, str):
                self.portrait.configure(image=self.app.poses["inspect"])
                self._text(result)
                self.hint.configure(text="Check again before retrying.", foreground=WARN)
                self.app.notice("TV setup incomplete. Installed packages and drivers may remain.")
                return
            done(result)

        self.app.run(label, wrapped, finished)
        self.navigation()

    def check_tv(self):
        if self.app.busy:
            self.app.root.bell()
            return
        target = self.target
        if target is None:
            self.tv_device.configure(text="No device selected.")
            self.tv_unavailable("Choose a device at the start of this guide to check its supported setup.")
            return
        location = (f"{target['adapter']} · " if target["adapter"] else "")
        location += f"USB {target['port']} · {target['id']}" if target["port"] else "No matched USB adapter"
        self.tv_device.configure(text=f"Selected device: {target['name']}\n{location}")
        if not self.target_connected:
            self.tv_unavailable("The selected device or its USB path is no longer available. Reconnect it and "
                                "choose Refresh devices on the first step before trying setup again.")
        elif target["kind"] in ("bluetooth", "bluetooth-controller") or not target["id"].startswith("2dc8:"):
            self.tv_unavailable("Automatic TV setup is currently available for an 8BitDo USB receiver with physical "
                                "gamepad input. It is unavailable for the device you selected. "
                                "Your USB wake choice is kept; continue to test this device's supported functions. "
                                "The optional manual shortcut below can still be reviewed separately.")
        else:
            port, identity = target["port"], target["id"]
            self._run("Checking recommended setup", lambda: quicksetup.check(port, expected_id=identity), self.show)

    def tv_unavailable(self, reason):
        self._invalidate_plan()
        self._text(reason)
        self.hint.configure(text="You can skip this optional step and continue to testing.", foreground=CYAN)
        self.navigation()

    def show(self, plan):
        target = self.target
        if (not target or not self.target_connected or
                (not plan.blockers and (plan.port, plan.identity) != (target["port"], target["id"]))):
            self.tv_unavailable("The setup result does not match your selected device. Choose Check again "
                                "before applying any changes.")
            return False
        if self.observed_tv is not None and self.observed_tv != plan:
            self.outcomes.reset(self.target)
        self.observed_tv = plan
        self.plan = plan
        self.portrait.configure(image=self.app.poses["inspect" if plan.blockers else "setup"])
        if plan.actions and not plan.blockers:
            self._text("\n".join(["PudgyPad will make these changes", *plan.actions, "", "Checks", *plan.checks]))
        else:
            self._text("\n".join([*plan.blockers, "", *plan.checks]) if plan.blockers else plan.summary())
        if hasattr(self, "plan_summary"):
            summary = ("\n".join(plan.blockers) if plan.blockers else
                       "PudgyPad will make these changes:\n" + "\n".join(plan.actions) if plan.actions else
                       "Your TV setup is configured. Continue to try it on your hardware.")
            self.plan_summary.configure(text=summary)
        self.submit.state(["disabled"])
        if plan.blockers:
            self.hint.configure(text="Resolve the items above and check again, or skip this optional step.", foreground=WARN)
        elif plan.ready:
            self.hint.configure(text="TV setup is configured. Continue to test it on your hardware.", foreground=MINT)
        else:
            self.hint.configure(text="Apply recommended setup runs these steps for you. "
                                "Approve the desktop administrator prompt if requested.", foreground=CYAN)
            self.submit.state(["!disabled"])
        self.navigation()
        return True

    def apply(self):
        plan = self.plan
        if self.app.busy or not plan or plan.blockers or plan.ready or not self.target_connected:
            return
        if (plan.port, plan.identity) != (self.target["port"], self.target["id"]):
            self.tv_unavailable("The selected device changed. Check again before applying its setup.")
            return
        self.outcomes.reset(self.target)

        def done(result):
            if not self.show(result):
                return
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
            if result.ready:
                self.go(3, check=False)

        self._run("Applying and verifying TV setup", lambda: quicksetup.apply(plan), done)
