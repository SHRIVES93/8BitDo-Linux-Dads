"""Walk through Plasma, Steam Input and the controller test."""
from tkinter import messagebox, ttk

from .. import APP_NAME, shortcut
from .components import BG, CYAN, INK, MINT, MUTED, PANEL, WARN, button, message, row
from .settings import REFRESH_NOTICE


class ShortcutWizard:
    """Connect a Plasma command to Xbox/Guide/Home without editing Steam files."""

    def __init__(self, app, parent=None):
        self.app = app
        pane = app.page("Shortcut") if parent is None else parent
        steps = row(pane)
        self.labels, self.pages = [], []
        for name in ("1   Keyboard", "2   Steam Input", "3   Test"):
            label = ttk.Label(steps, text=name, font=("sans", 11, "bold"), padding=(12, 7))
            label.pack(side="left", fill="x", expand=True, padx=(0, 4))
            self.labels.append(label)
            self.pages.append(ttk.Frame(pane))

        keyboard, steam, test = self.pages
        message(keyboard, "Refresh the TV on demand with Xbox/Guide/Home + X. Choose a keyboard shortcut for Plasma "
                "Wayland or keep the one that already runs your TV script.")
        bar = row(keyboard)
        self.key = ttk.Combobox(bar, state="readonly", values=shortcut.KEYS, width=22)
        self.key.set(shortcut.DEFAULT_KEY)
        self.key.pack(side="left", padx=(0, 10))
        self.key.bind("<<ComboboxSelected>>", self.reset)
        button(bar, "Check shortcut", self.check)
        button(bar, "Check display tools", lambda: app.open_system_checks("display"))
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

        message(test, "Keep the PC awake. By default, each shortcut blanks all screens for two "
                "seconds and HDMI audio can pause. With HDMI Slap enabled, the shortcut requests "
                "the PC input. Test display only always blanks the screens.", WARN)
        self.keyboard_test = ttk.Label(test, wraplength=660, justify="left")
        self.keyboard_test.pack(anchor="w", pady=6)
        message(test, "2. With Steam running, hold Xbox/Guide/Home and tap X. Check that the picture "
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
            self.chord.configure(text=f"Xbox/Guide/Home + X    →    {key}")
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
                "Create Plasma shortcut?", f"Register {key} for your account? With HDMI Slap enabled, "
                "it requests the PC input. By default, "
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
