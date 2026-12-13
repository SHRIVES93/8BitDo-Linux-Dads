"""Offline player reference. Reading a page never runs the action it describes."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from .components import BG, CYAN, INK, MINT, MUTED, PANEL, row


# Keys are the exact destination names used by the desktop notebooks.
TOPICS = {
    "Home": ("setup", "First game tonight?", (
        ("1   Connect",
         "Use a local KDE Plasma Wayland session. Plug in your 2.4 GHz receiver and turn on "
         "your 8BitDo controller in XInput mode. Wait for it to connect."),
        ("2   Review the plan",
         "Select your receiver on Home. Read the proposed changes, then choose Set everything up "
         "for me. Approve any required packages. If setup stops, fix the item shown and choose "
         "Check again. Use Customize for individual settings or Bluetooth pairing."),
        ("3   Test while Linux is awake",
         "After connection, tap Xbox alone once. All screens go dark for two seconds. HDMI audio "
         "may briefly drop out. Later taps work normally until you reconnect. Steam may open Guide."),
        ("Ready to play",
         "Launch Steam Big Picture opens Steam now. Save your game before Try suspend. "
         "Keep a keyboard handy in case the receiver cannot wake your PC."),
    )),
    "USB & receiver": ("play", "Pick your TV trigger", (
        ("Find your controller",
         "Choose Refresh devices with the controller connected. Select the physical 8BitDo pad "
         "and check for gamepad input. The watcher covers pads sharing that USB ID."),
        ("Refresh TV when",
         "Choose First Xbox tap after connection or Controller reconnects, then Apply trigger. "
         "The selector shows recognized saved settings; choosing a value alone changes nothing."),
        ("First Xbox tap after connection  •  Default",
         "Press and release Xbox by itself after connecting. One successful tap refreshes all "
         "screens per connection. HDMI audio may pause for a moment."),
        ("Controller reconnects",
         "This replaces the tap. It needs a receiver whose gamepad input disappears and returns "
         "as you power the controller off and on. Reconnect after enabling it to test."),
        ("Stop or inspect",
         "Turn off controller refresh removes the trigger. Preview wake path shows the USB device "
         "and hubs. Waking Linux itself depends on your firmware and hardware."),
    )),
    "Bluetooth": ("inspect", "Pair over Bluetooth", (
        ("Before you scan",
         "Turn on Bluetooth on the PC. Put the controller in pairing mode using its manual. "
         "If the tools are missing, choose Check Bluetooth tools."),
        ("New controller",
         "Choose Scan for 10 seconds. Check the name and address before selecting your own "
         "controller and choosing Pair & connect. Approve the pairing if asked."),
        ("Already paired?",
         "Choose Known devices, select the controller and choose Reconnect. Test a game in Steam. "
         "Bluetooth pairing by itself does not enable the USB receiver’s TV trigger."),
    )),
    "After resume": ("sleep", "Get back to Big Picture", (
        ("Choose your Steam client",
         "Select auto, native or flatpak. Check Open Steam Big Picture. Leave Steam running "
         "unless you also choose Allow starting Steam when closed. If a sleep hook already "
         "opens Steam, keep only one Big Picture action enabled."),
        ("One TV refresh is enough",
         "Choose Leave screens unchanged to rely on your controller. An automatic refresh "
         "affects all screens and may interrupt HDMI audio. Switching resolution can cause "
         "loud soundbar noise. Saving validates the selected modes; use Test resume actions "
         "when you are ready to try them."),
        ("Save and check",
         "Set Delay in seconds to give your TV time to reconnect. Choose Save settings. "
         "Check status, then enable Run actions after resume if you need the listener. "
         "Enabling starts it now and at login. Test resume actions runs your saved actions now."),
    )),
    "Recovery": ("settings", "Keep your working setup", (
        ("Save setup for login",
         "Automatic setup offers this after verification. Upgrading? Save once while everything "
         "works. Desktop login checks saved preferences, enabled services and the managed TV "
         "shortcut. The controller can be off."),
        ("Repair now",
         "Restore the saved setup without launching Steam or refreshing the TV. External edits "
         "can be replaced. Save again after intentional manual changes. Turn off login repair "
         "removes the saved copy and keeps current settings."),
        ("Check status",
         "Inspect the saved repair setup without running Steam or refreshing screens. "
         "Resume activation and testing are together on After resume."),
    )),
    "Shortcut": ("ready", "A second chance for the TV", (
        ("1   Choose keys on Plasma 6 Wayland",
         "Check shortcut, then Create shortcut or Use existing shortcut. Test the keys while "
         "the PC is awake. All screens briefly go dark and HDMI audio can pause."),
        ("2   Map Xbox + X in Steam",
         "Use Open Steam settings. Under Controller → Guide Button Chord Layout → Edit Layout "
         "→ Buttons, check X for an existing action. Assign Ctrl to X. Add Alt, Shift and the "
         "letter shown in the wizard as sub commands. Leave Cycle Commands off. Save in Steam."),
        ("3   Try it",
         "With Steam running, hold Xbox and tap X. You can repeat this refresh without "
         "reconnecting. If only the keyboard works, check the chord layout. Removing the "
         "Plasma shortcut leaves the Steam mapping in place."),
    )),
    "Troubleshoot": ("inspect", "What went wrong?", (
        ("Receiver lights up, PC stays asleep",
         "Try the keyboard or power button. Check USB wake in firmware and Preview wake path "
         "under USB & receiver. A connection light alone cannot confirm Linux woke up."),
        ("PC awake, TV blank",
         "Check the TV input. Choose Check again and review TV refresh. Test TV refresh "
         "briefly blanks every display and can interrupt HDMI audio. If it works, check the "
         "receiver trigger and reconnect before your next Xbox tap."),
        ("Picture back, Steam missing",
         "Check After resume, its status and the selected Steam client. "
         "Use System checks for missing software. New test report saves a private draft for "
         "you to review before sharing."),
    )),
    "System checks": ("coffee", "Check your tools", (
        ("Choose features",
         "Core tools and the desktop app are always checked. Select USB tools and Plasma "
         "display for receiver setup, or Bluetooth for pairing. Choose Check again."),
        ("Review before installing",
         "Read the package list. Install missing packages uses your system package manager "
         "and may ask for authentication. If needed, use Copy terminal command and review it "
         "in a terminal before running it."),
        ("Return to setup",
         "Choose Check again to verify the tools, then return to Home. Clearing a checkbox "
         "leaves installed software in place."),
        ("Optional Decky integration",
         "The Decky section checks its loader service and Button Buddy plugin files separately. "
         "Choose Check Decky when you need it, and use the installation guides if needed. A running service "
         "does not confirm Steam loaded the tab or plugin; check the Quick Access Menu too. "
         "Desktop package checks run without scanning optional Decky installations."),
    )),
}


class UserGuide:
    def __init__(self, app):
        self.app = app
        self.window = win = tk.Toplevel(app.root)
        win.title("User guide  ·  Button Buddy ’95")
        win.transient(app.root)
        win.configure(bg=BG)
        win.geometry("810x610")
        win.minsize(560, 380)
        win.bind("<Escape>", lambda _: win.destroy())
        body = ttk.Frame(win, padding=16)
        body.pack(fill="both", expand=True)
        nav = ttk.Frame(body)
        nav.pack(side="left", fill="y", padx=(0, 16))
        ttk.Label(nav, text="PLAYER 1   /   GUIDE", foreground=MINT,
                  font=("monospace", 11, "bold")).pack(anchor="w", pady=(12, 16))
        self.menu = tk.Listbox(nav, bg=BG, fg=INK, selectbackground="#115860",
                               selectforeground=INK, font=("sans", 12), width=16, height=8,
                               exportselection=False, activestyle="none", relief="flat",
                               highlightcolor=CYAN, highlightbackground=BG)
        self.menu.pack(fill="both", expand=True)
        self.menu.insert("end", *TOPICS)
        self.menu.bind("<<ListboxSelect>>", self.select)
        ttk.Button(nav, text="Close   Esc", command=win.destroy).pack(fill="x")
        page = ttk.Frame(body)
        page.pack(fill="both", expand=True)
        header = row(page)
        self.portrait = ttk.Label(header)
        self.portrait.pack(side="left", padx=(0, 10))
        self.heading = ttk.Label(header, foreground="#fff1d6", font=("sans", 15, "bold"))
        self.heading.pack(side="left", fill="x", expand=True)
        self.heading.bind("<Configure>", lambda e: self.heading.configure(wraplength=max(100, e.width - 4)))
        footer = ttk.Frame(page)
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        self.jump = ttk.Button(footer, style="Primary.TButton", command=self.open_page)
        self.jump.pack(side="right")
        self.hint = ttk.Label(footer, foreground=MUTED)
        self.hint.pack(side="left")
        self.text = ScrolledText(page, bg=PANEL, fg=INK, wrap="word", font=("sans", 11),
                                 width=30, height=8, relief="flat", padx=15, pady=8,
                                 takefocus=True, spacing2=2)
        self.text.pack(fill="both", expand=True)
        self.text.tag_configure("step", foreground=CYAN, font=("sans", 11, "bold"),
                                spacing1=10, spacing3=3)
        self.text.bind("<Tab>", lambda e: self._focus(e.widget.tk_focusNext()))
        self.text.bind("<Shift-Tab>", lambda e: self._focus(e.widget.tk_focusPrev()))

    @staticmethod
    def _focus(widget):
        widget.focus_set()
        return "break"

    def show(self, topic):
        index = tuple(TOPICS).index(topic)
        self.menu.selection_clear(0, "end")
        self.menu.selection_set(index)
        self.menu.activate(index)
        self.menu.see(index)
        self.select()
        self.window.deiconify()
        self.window.lift()
        self.menu.focus_set()

    def select(self, _event=None):
        if not self.menu.curselection():
            return
        self.topic = self.menu.get(self.menu.curselection()[0])
        pose, title, steps = TOPICS[self.topic]
        self.portrait.configure(image=self.app.poses[pose])
        self.heading.configure(text=title)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for name, body in steps:
            self.text.insert("end", name + "\n", "step")
            self.text.insert("end", body + "\n", ())
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)
        self.jump.configure(text="Open " + self.topic)
        self.hint.configure(text="")

    def open_page(self):
        app = self.app
        if app.busy:
            self.hint.configure(text="Please wait…")
            return
        if self.topic == "Home":
            app.repair("Home")
        elif self.topic == "Troubleshoot":
            app.open_troubleshoot()
        elif self.topic == "System checks":
            app.open_system_checks()
        elif self.topic in app.pages:
            app.open_settings(self.topic)
        self.window.destroy()
