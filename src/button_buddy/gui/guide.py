"""A repeatable first-run tour. Actions open the existing setup controls."""
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from .commands import command
from .quick_setup import QuickSetup

from .. import config
from .components import CYAN, INK, MINT, MUTED, PANEL, button, row


def first_run(settings, template, marker):
    """The home installer pre-populates the settings file on a fresh install."""
    try:
        return not marker.exists() and (
            not settings.exists() or settings.read_bytes() == template.read_bytes())
    except OSError:
        return False


def dismiss(marker):
    """Only record an explicit skip or finish. Never rewrite an existing file."""
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        marker.touch(mode=0o600, exist_ok=False)
    except FileExistsError:
        pass


class SetupGuide:
    """Guide new players without changing their controllers or desktop."""

    def __init__(self, app):
        self.app = app
        self.marker = config.CONFIG.with_name("setup-seen")
        self.pane = app.home
        self.walkthrough = ttk.Frame(self.pane)
        self.quick = QuickSetup(self)
        self.cards = []
        self.links = {}
        self.steps = []
        style = ttk.Style(app.root)
        style.configure("Filled.TFrame", background=MINT)
        style.configure("Empty.TFrame", background=PANEL)

        bar = row(self.walkthrough)
        self.icon = app.icon.subsample(5)
        self.portrait = ttk.Label(bar, image=self.icon)
        self.portrait.pack(side="left", padx=(0, 16))
        heading = ttk.Frame(bar)
        heading.pack(side="left", fill="x", expand=True)
        self.counter = ttk.Label(heading, foreground=CYAN, font=("monospace", 10, "bold"))
        self.counter.pack(anchor="w")
        self.title = ttk.Label(heading, font=("sans", 17, "bold"), foreground="#fff1d6")
        self.title.pack(anchor="w", pady=(3, 0))
        self.progress = row(heading)

        navigation = ttk.Frame(self.walkthrough)
        navigation.pack(side="bottom", fill="x", pady=(10, 0))
        self.skip = button(navigation, "Skip setup", self.close)
        button(navigation, "Automatic setup", self.automatic)
        self.next = ttk.Button(navigation, style="Primary.TButton", command=self.advance)
        self.next.pack(side="right")
        self.back = ttk.Button(navigation, text="Back", command=lambda: self.show(self.index - 1))
        self.back.pack(side="right", padx=8)

        self.card("Check your setup",
                  "Start with the tools you need. Choose Bluetooth for pairing, USB tools for "
                  "receiver wake settings or Plasma display for your TV.",
                  "Review the package list before installing. Choose Back to app to continue here.",
                  ("Check dependencies", app.toggle_dependencies),
                  ("Check compatibility", self.diagnose))
        self.report = ScrolledText(self.cards[0][1], height=6, bg=PANEL, fg=INK, wrap="word",
                                   relief="flat", padx=10, pady=8, state="disabled")
        self.card("Connect a controller",
                  "For a cable or 2.4 GHz receiver, plug it in and turn on the controller. "
                  "Wait for it to connect, then look for gamepad inputs under USB & receiver.",
                  "Using Bluetooth? Enable it on your computer, put the controller in pairing "
                  "mode and start a scan on the Bluetooth tab.",
                  ("USB & receiver", self.open_page("USB & receiver")),
                  ("Bluetooth", self.open_page("Bluetooth")))
        self.card("Optional Xbox + X fallback",
                  "On Plasma 6 Wayland, check a keyboard shortcut or keep your working TV "
                  "script. Follow the Shortcut wizard to assign those keys to Xbox + X in Steam.",
                  "Test with the PC awake. Hold Xbox and tap X. A refresh briefly turns all "
                  "screens off. Waking the computer itself depends on your hardware.",
                  ("Shortcut wizard", self.open_page("Shortcut")),
                  ("Steam settings", app.shortcut_wizard.open_steam))
        self.card("Return to Big Picture",
                  "For automatic actions, check After resume and the listener status in Service. "
                  "Leave Steam running unless you allow it to start when closed.",
                  "Already opening Big Picture with a sleep hook? Keep one Steam action enabled "
                  "to avoid duplicate requests. The manual TV shortcut works without the listener.",
                  ("After resume", self.open_page("After resume")),
                  ("Service", self.open_page("Service")))
        self.show(0)
        self.quick.pane.pack(fill="both", expand=True)
        if not first_run(config.CONFIG, config.EXAMPLE, self.marker):
            self.quick.welcome.configure(text="Welcome back, Player 1.")

    def manual(self):
        self.quick.pane.pack_forget()
        self.walkthrough.pack(fill="both", expand=True)

    def automatic(self):
        self.walkthrough.pack_forget()
        self.quick.pane.pack(fill="both", expand=True)
        self.quick.check()

    def card(self, title, text, hint, *actions):
        segment = ttk.Frame(self.progress, height=4)
        segment.pack(side="left", expand=True, fill="x", padx=(0, 5))
        self.steps.append(segment)
        panel = ttk.Frame(self.walkthrough)
        for body, color in ((text, INK), (hint, MUTED)):
            label = ttk.Label(panel, text=body, foreground=color, justify="left", wraplength=640)
            label.pack(fill="x", pady=(0, 10))
            label.bind("<Configure>", lambda event: event.widget.configure(wraplength=max(160, event.width - 6)))
        actions_bar = row(panel)
        for i, (name, action) in enumerate(actions):
            self.links[name] = button(actions_bar, name, action, i == 0)
        self.cards.append((title, panel))

    def diagnose(self):
        def show(text):
            self.report.configure(state="normal")
            self.report.delete("1.0", "end")
            self.report.insert("1.0", text)
            self.report.configure(state="disabled")
            self.report.pack(expand=True, fill="both", pady=(8, 0))
            self.app.notice("Local report ready. No changes made.")

        self.app.run("Checking compatibility", lambda: command("doctor"), show)

    def open_page(self, name):
        def go():
            if self.app.busy:
                self.app.root.bell()
                return
            self.app.open_settings(name)
            self.app.notice("Return to Home to continue the guide.")
        return go

    def show(self, index):
        self.portrait.configure(image=self.app.poses[("setup", "inspect", "settings", "sleep")[index]])
        self.index = index
        for _, card in self.cards:
            card.pack_forget()
        title, card = self.cards[index]
        self.counter.configure(text=f"PLAYER 1   /   SETUP   {index + 1:02d} OF {len(self.cards):02d}")
        self.title.configure(text=title)
        for i, segment in enumerate(self.steps):
            segment.configure(style="Filled.TFrame" if i <= index else "Empty.TFrame")
        self.next.configure(text="Finish" if index + 1 == len(self.cards) else "Next")
        self.back.state(["disabled" if index == 0 else "!disabled"])
        card.pack(fill="both", expand=True, pady=(10, 0))

    def advance(self):
        if self.index + 1 == len(self.cards):
            self.close()
        else:
            self.show(self.index + 1)

    def close(self):
        self.app.open_settings("USB & receiver")
        self.walkthrough.pack_forget()
        self.quick.pane.pack(fill="both", expand=True)
        self.show(0)
        self.remember()

    def remember(self):
        try:
            dismiss(self.marker)
        except OSError:
            self.app.notice("Could not save your choice. Setup may open next time.")
        else:
            self.app.notice("Open Home any time to revisit the guide.")
