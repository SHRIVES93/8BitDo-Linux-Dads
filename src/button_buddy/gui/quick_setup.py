"""One reviewed action for the receiver setup, alongside the manual guide."""
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from .. import config, quicksetup
from .commands import command
from .components import CYAN, INK, MINT, PANEL, WARN, button, message, row
from .settings import DISPLAY_ACTIONS, DISPLAY_KEYS


class QuickSetup:
    def __init__(self, guide):
        self.guide, self.app = guide, guide.app
        self.plan = None
        self.ports = []
        self.pane = ttk.Frame(guide.pane)
        header = row(self.pane)
        self.portrait = ttk.Label(header, image=self.app.poses["setup"])
        self.portrait.pack(side="left", padx=(0, 12))
        self.welcome = ttk.Label(header, text="Hey, champ. Let’s get you gaming.",
                                 font=("sans", 15, "bold"), foreground="#fff1d6")
        self.welcome.pack(side="left")
        self.advanced = ttk.Button(header, text="Advanced · Step by step", command=guide.manual)
        self.advanced.pack(side="right")
        message(self.pane, "Automatic setup   /   Plug in your USB receiver and turn on the controller. "
                "We’ll check your desktop before changing anything.")
        devices = row(self.pane)
        ttk.Label(devices, text="Receiver", foreground=CYAN).pack(side="left", padx=(0, 10))
        self.choice = ttk.Combobox(devices, width=28, state="readonly")
        self.choice.pack(side="left", padx=(0, 10))
        self.choice.bind("<<ComboboxSelected>>", lambda _: self.check())
        self.retry = button(devices, "Check again", self.check)
        actions = ttk.Frame(self.pane)
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        self.submit = button(actions, "Set everything up for me", self.apply, True)
        self.submit.state(["disabled"])
        self.hint = ttk.Label(actions, text="Checking your desktop…", wraplength=285, foreground=MINT)
        self.hint.pack(side="left")
        self.skip = ttk.Button(actions, text="Customize", command=guide.close)
        self.skip.pack(side="right")
        self.play_bar = ttk.Frame(self.pane)
        self.play = button(self.play_bar, "Launch Steam Big Picture", self.launch, True)
        button(self.play_bar, "Check wake settings", lambda: self.app.open_settings("USB & receiver"))
        button(self.play_bar, "Try suspend", self.app.try_suspend)
        self.report = ScrolledText(self.pane, height=8, width=50, bg=PANEL, fg=INK,
                                   font=("sans", 11), relief="flat", padx=12, pady=10,
                                   wrap="word", state="disabled")
        self.report.pack(fill="both", expand=True)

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
        self.play_bar.pack_forget()
        self.plan = None
        self.submit.state(["disabled"])
        self.choice.state(["disabled"])
        self.skip.state(["disabled"])
        self.advanced.state(["disabled"])
        self.hint.configure(text=label + "…", foreground=CYAN)

        def wrapped():
            try:
                return work()
            except quicksetup.ERRORS as exc:
                return str(exc)

        def finished(result):
            self.choice.state(["!disabled", "readonly"])
            self.skip.state(["!disabled"])
            self.advanced.state(["!disabled"])
            if isinstance(result, str):
                self.portrait.configure(image=self.app.poses["inspect"])
                self._text(result)
                self.hint.configure(text="Check again before retrying.", foreground=WARN)
                self.app.notice("Setup incomplete. Installed packages and drivers may remain.")
                return
            done(result)

        self.app.run(label, wrapped, finished)

    def check(self):
        if self.app.busy:
            self.app.root.bell()
            return
        index = self.choice.current()
        port = self.ports[index] if 0 <= index < len(self.ports) else ""
        self._run("Checking your desktop", lambda: quicksetup.check(port), self.show)

    def show(self, plan):
        self.plan = plan
        self.play_bar.pack_forget()
        if plan.ready:
            self.play_bar.pack(side="bottom", fill="x", pady=6, before=self.report)
            self.play.state(["!disabled" if plan.steam_available else "disabled"])
        if plan.blockers:
            title, pose = "Let’s check a few things.", "inspect"
        elif plan.ready:
            title, pose = "You’re good to go, Player 1.", "ready"
        else:
            title, pose = "Let’s get you gaming.", "setup"
        self.portrait.configure(image=self.app.poses[pose])
        self.welcome.configure(text=title)
        self.ports = [port for port, _ in plan.choices]
        self.choice.configure(values=[f"{identity}   ·   {port}" for port, identity in plan.choices])
        if plan.port in self.ports:
            self.choice.current(self.ports.index(plan.port))
        else:
            self.choice.set("Choose a receiver" if self.ports else "No receiver detected")
        if plan.actions and not plan.blockers:
            self._text("\n".join(["Proposed changes", *plan.actions, "", "Checks", *plan.checks]))
        else:
            self._text("\n".join([*plan.blockers, "", *plan.checks]) if plan.blockers else plan.summary())
        self.submit.state(["disabled"])
        if plan.blockers:
            self.hint.configure(text="Resolve the items above, then check again.", foreground=WARN)
        elif plan.ready:
            self.hint.configure(text="Try reconnecting." if plan.trigger == "connect" else "Connected? Tap Xbox once.", foreground=MINT)
        else:
            self.hint.configure(text="Review the changes above. Linux may ask for your password.",
                                foreground=CYAN)
            self.submit.state(["!disabled"])

    def apply(self):
        plan = self.plan
        if self.app.busy or not plan or plan.blockers or plan.ready:
            return

        def done(result):
            self.show(result)
            # Setup is a writer too: advance the desktop's revision and retain
            # unrelated edits the user left in Customize before returning Home.
            pending = {key: value.get() for key, value in self.app.values.items()
                       if key not in plan.changes and value.get() != self.app.loaded_settings[key]}
            if any(key in pending for key in DISPLAY_KEYS):
                pending.update({key: self.app.values[key].get() for key in DISPLAY_KEYS
                                if key not in plan.changes})
            self.app.set_settings(*config.snapshot())
            for key, value in pending.items():
                self.app.values[key].set(value)
            flags = tuple(self.app.values[key].get() for key in DISPLAY_KEYS)
            self.app.action.set(next(name for name, options in DISPLAY_ACTIONS.items() if options == flags))
            self.app.display_options()
            self.guide.remember()
            self.app.notice("Setup verified. " + result.instruction)

        self._run("Applying and verifying setup", lambda: quicksetup.apply(plan), done)
