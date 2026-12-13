"""Steam and display options for the shared desktop window."""
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk

from .. import config, display, session
from .commands import command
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
        self.listener_at_login = False
        self.resume_enabled = tk.BooleanVar(value=False)
        self.resume_toggle = ttk.Checkbutton(bar, text="Run actions after resume",
                                             variable=self.resume_enabled, command=self.change_resume_enabled)
        self.resume_toggle.pack(side="left", padx=(0, 12))
        self.resume_toggle.state(["disabled"])
        button(bar, "Check status", self.check_resume_status)
        button(bar, "Test resume actions", self.test_resume_actions)
        self.resume_state = ttk.Label(pane, text="Check status to inspect the resume listener.", wraplength=690)
        self.resume_state.pack(anchor="w", pady=(0, 5))
        message(pane, "Enabling starts the listener now and at login. Save settings before testing; "
                "the test runs your saved Steam and display actions.")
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

    def check_resume_status(self):
        if not self.busy:
            self.run("Checking resume actions", lambda: session.unit_state(session.UNIT), self.show_resume_status)

    def show_resume_status(self, unit):
        self.listener_at_login = unit.get("UnitFileState") == "enabled"
        self.resume_enabled.set(self.listener_at_login)
        loaded = unit.get("LoadState") == "loaded"
        self.resume_toggle.state(["!disabled" if loaded else "disabled"])
        if not loaded:
            text = ("Resume service is missing. Reinstall Button Buddy and check again."
                    if unit.get("LoadState") == "not-found" else
                    "Resume status is unavailable. Check your desktop session and try again.")
        else:
            now = {"active": "running now", "inactive": "stopped now", "failed": "failed"}.get(
                unit.get("ActiveState"), "current state unknown")
            text = f"{'On' if self.listener_at_login else 'Off'} at login · {now}."
        self.resume_state.configure(text=text)

    def change_resume_enabled(self):
        if self.busy:
            self.resume_enabled.set(self.listener_at_login)
            return
        action = "enable" if self.resume_enabled.get() else "disable"
        self.resume_toggle.state(["disabled"])

        def work():
            error = None
            try:
                command(action)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                error = exc
            return session.unit_state(session.UNIT), error

        def done(result):
            unit, error = result
            self.show_resume_status(unit)
            if error:
                messagebox.showerror("Resume actions", str(error), parent=self.root)

        self.run("Updating resume actions", work, done)

    def test_resume_actions(self):
        if self.busy:
            return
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
        self.run("Testing reviewed resume actions", lambda: session.resume(settings=values),
                 lambda _: self.notice("Reviewed resume actions requested. Saved preferences are unchanged."))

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
