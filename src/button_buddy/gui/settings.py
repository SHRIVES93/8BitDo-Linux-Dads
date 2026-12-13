"""Steam and display options for the shared desktop window."""
import tkinter as tk
from tkinter import messagebox, ttk

from .. import config, display
from .components import WARN, button, checkbox, message, row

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


class ResumePage:
    def options_page(self):
        pane = self.page("After resume")
        self.loaded_settings, self.settings_revision = config.snapshot()
        self.values = {k: tk.StringVar(value=v) for k, v in self.loaded_settings.items()}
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
        bar = row(pane)
        button(bar, "Save settings", self.save, True)
        button(bar, "Reload settings", self.reload_settings)

    def set_settings(self, values, revision):
        self.loaded_settings, self.settings_revision = values, revision
        for key, value in values.items():
            self.values[key].set(value)
        flags = tuple(values[key] for key in DISPLAY_KEYS)
        self.action.set(next(name for name, options in DISPLAY_ACTIONS.items() if options == flags))
        self.display_options()

    def reload_settings(self):
        if self.busy:
            return
        if any(value.get() != self.loaded_settings[key] for key, value in self.values.items()):
            if not messagebox.askyesno("Reload saved settings?", "Discard your unsaved changes?",
                                      default="no", parent=self.root):
                return
        self.run("Reading settings", config.snapshot, lambda data: self.set_settings(*data))

    def display_options(self, _event=None):
        for key, flag in zip(DISPLAY_KEYS, DISPLAY_ACTIONS[self.action.get()]):
            self.values[key].set(flag)
        self.mode_panel.pack_forget()
        self.refresh_panel.pack_forget()
        if self.values["REFRESH_DISPLAY_MODE"].get() == "1":
            self.mode_panel.pack(fill="x")
        elif self.values["REFRESH_DISPLAY_DPMS"].get() == "1":
            self.refresh_panel.pack(fill="x")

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
            with config.transaction():
                if config.revision(config.load()) != self.settings_revision:
                    raise config.SettingsConflict("Settings changed in another window. Reload settings and try again.")
                if cycle:
                    config.validate(changes)
                    display.cycle(changes["KSCREEN_OUTPUT"], changes["KSCREEN_TEMP_MODE"],
                                  expected=changes["KSCREEN_RETURN_MODE"])
                config.save(changes, accept_risk=cycle, expected_revision=self.settings_revision)
                return config.snapshot()

        def saved(data):
            # Keep edits made while the worker waited for a lock or checked displays.
            self.loaded_settings, self.settings_revision = data
            self.notice("Saved. Changes take effect on the next resume.")

        self.run("Saving settings", write, saved)
