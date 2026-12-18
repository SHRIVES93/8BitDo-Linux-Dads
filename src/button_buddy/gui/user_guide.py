"""Offline player reference. Reading a page never runs the action it describes."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from .components import BG, CYAN, INK, MINT, MUTED, PANEL, ScrollablePage, row


POWER_ON_HELP = ("Power on after shutdown",
    "PudgyPad reads the local motherboard and BIOS details automatically and compares them with "
    "reviewed manufacturer guidance. The card distinguishes documented motherboard support, an explicit "
    "manufacturer restriction and an unknown model. Choose Show power-on guidance for the applicable "
    "BIOS steps and a separate optional shutdown test. The app does not change firmware or shut down "
    "the PC. The selected receiver still needs its own test; a USB wake On flag or a working sleep "
    "test cannot establish power-on from shutdown. Unknown does not mean unsupported.")


# Keys are the exact destination names used by the desktop notebooks.
TOPICS = {
    "Home": ("setup", "Set up your controllers", (
        ("Using Remote Desktop (RDP) or SSH?",
         "Set up and test on the TV or monitor you’ll play on. If the PC is at the sign-in screen, "
         "Linux may give that screen control of the gamepad. If you see “Permission denied,” unlock "
         "your desktop at the PC, reopen PudgyPad there and choose Refresh devices."),
        ("Choose a model and colorway",
         "Search the offline catalog and choose All, Verified or Unverified. A check marks models "
         "with a recorded test. Select a photo to see the tested setup, or choose I’m not sure / another "
         "controller. Choose Continue to pick an optional colorway or edition, name, label color and "
         "preferred player. For the Rare 40th Anniversary Edition, choose the Ultimate 3-mode Controller "
         "for Xbox and then the Rare edition. The photo may show a different finish. Save & connect "
         "stores a private local label without changing hardware or Steam. Colors do not change LEDs. "
         "Home shows your saved cards when you return; Edit changes a label and Add a controller creates another."),
        ("Find the Xbox/Guide/Home button",
         "Xbox/Guide/Home means the controller's system button. Use the Xbox, Guide or Home button "
         "on your model; these are alternative labels for one button."),
        ("1   Connect",
         "Plug in your receivers and turn on your controllers. Refresh devices lists detected USB "
         "controllers, receivers and Bluetooth adapters, plus connected Bluetooth controllers. "
         "Choose its connection card, then Use this device. This links your label without applying hardware "
         "settings. Show device details reveals the USB table. Show other USB devices too helps find an "
         "unidentified receiver; check its name and ID first. A Bluetooth "
         "controller can use its USB adapter when the physical connection is known. The guide keeps "
         "this device selected for the following steps; it never substitutes another receiver."),
        ("2   USB wake",
         "Off means USB wake is disabled. Choose Use this adapter and enable wake. PudgyPad "
         "enables this adapter and the external hubs shown, remembers the choice after restart and "
         "checks the result before continuing. Approve the desktop administrator prompt. If wake "
         "is already On, choose Use this adapter and save wake. Shared hubs can affect other devices. "
         "Skip USB wake makes no further changes. Manual off, temporary choices and restoration "
         "remain in Customize → USB & receiver. No terminal is needed."),
        POWER_ON_HELP,
        ("3   TV & Steam",
         "For the selected 8BitDo USB receiver on Plasma Wayland, choose Apply recommended setup "
         "after reading what PudgyPad will change. It installs supported missing tools, loads "
         "the system driver if needed and configures its services, then verifies the result. Approve "
         "the desktop administrator prompt if requested. Check again after fixing a blocker. "
         "Optional Xbox/Guide/Home + X shortcut opens here too. You can skip this step and keep existing TV settings."),
        ("4   Test & finish",
         "Follow each question and choose Yes, it worked, No, it didn't or Not tested. Next check "
         "moves through Steam input, the controller TV trigger while awake, controller wake, picture "
         "and sound after resume. The guide explains what to try after a failure. Launch Steam Big "
         "Picture opens Steam now. Test screen refresh only tests the display command. Save work "
         "before Try suspend. With a USB receiver, leave it plugged in and turn the controller off first. "
         "With PC Bluetooth, stay connected until the PC sleeps, then turn the controller off if needed. "
         "After 15 seconds asleep (20 for a docked Pro 3), turn it back on in the same mode. "
         "If a keyboard or power button woke the PC, do not count it as controller "
         "wake. Dated answers are saved privately per connection; relevant setup changes require a retest. "
         "Finish setup preserves your answers and applies no extra changes."),
        ("Check the player in Steam",
         "Preferred player is your own preference, not Steam's live controller order. Choose Steam player "
         "on a saved card and open Big Picture. Identify the controller in Steam and check the game's "
         "controller order when available. Select the observed player and I checked this in Steam. "
         "The app saves your observation with a UTC date; it never reads or sets Steam's live order. "
         "A changed model, connection or preferred player clears the old check. Names and colors keep it."),
        ("Tinker when needed",
         "Show technical details expands the TV setup checks. Customize has individual settings and "
         "Troubleshoot has diagnostics and recovery. Save for later returns to your saved cards. "
         "If another window changes the labels, Reload controller labels discards your form and reads "
         "the current saved data. Removing a label leaves hardware and Steam settings intact.\n\n"
         "Use Ctrl+Shift+plus to zoom in, Ctrl+minus to zoom out and Ctrl+0 to reset. "
         "The percentage button switches to desktop size. Changes last until you close the app. "
         "System prompts follow your desktop's accessibility settings."),
    )),
    "USB & receiver": ("play", "Choose wake and TV controls", (
        ("Choose one connected USB device",
         "Refresh devices and select a row. USB ports distinguish receivers with the same ID. "
         "Show other USB devices too includes unidentified devices without claiming controller support. "
         "Bluetooth wake belongs to the adapter and can affect its paired devices together. Choose "
         "Guided setup to carry this device into Home, where PudgyPad reviews and applies supported "
         "actions for you. There is no wake preview command to paste."),
        ("USB wake on or off",
         "Use Turn USB wake on or Turn USB wake off for this device. Remember after restart saves "
         "the choice; Save current choice can remember an already-enabled setting. Including external "
         "hubs is optional and can affect other devices. Root hubs and the host are observe-only. "
         "An On flag still needs a physical wake test and compatible BIOS/UEFI settings."),
        POWER_ON_HELP,
        ("Restore the earlier wake policy",
         "Restore previous settings removes the managed choice and restores the original flags "
         "on matching hardware. Hubs needed by another saved controller remain enabled. This is "
         "different from deliberately saving wake Off. Administrator approval uses the desktop prompt."),
        ("Refresh TV when",
         "Choose First Xbox/Guide/Home tap after connection or Controller reconnects, then Apply trigger. "
         "The selector shows recognized saved settings; choosing a value alone changes nothing. "
         "The TV watcher requires an 8BitDo USB gamepad and covers pads sharing that USB ID."),
        ("First Xbox/Guide/Home tap after connection  •  Default",
         "Press and release Xbox/Guide/Home by itself after connecting. One successful tap refreshes all "
         "screens per connection. HDMI audio may pause for a moment."),
        ("Controller reconnects",
         "This replaces the tap. It needs a receiver whose gamepad input disappears and returns "
         "as you power the controller off and on. Reconnect after enabling it to test."),
        ("Stop the TV trigger",
         "Turn off controller refresh removes the TV watcher. It does not turn off USB wake. "
         "Waking Linux and refreshing its displays are separate actions."),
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
         "the PC is awake. By default, screens briefly go dark and HDMI audio can pause."),
        ("2   Map Xbox/Guide/Home + X in Steam",
         "Use Open Steam settings. Under Controller → Guide Button Chord Layout → Edit Layout "
         "→ Buttons, check X for an existing action. Assign Ctrl to X. Add Alt, Shift and the "
         "letter shown in the wizard as sub commands. Leave Cycle Commands off. Save in Steam."),
        ("3   Try it",
         "With Steam running, hold Xbox/Guide/Home and tap X. You can repeat this refresh without "
         "reconnecting. If only the keyboard works, check the chord layout. Removing the "
         "Plasma shortcut leaves the Steam mapping in place."),
        ("Optional HDMI Slap",
         "With a separate Pulse-Eight USB-CEC adapter you can request the PC input with the same "
         "shortcut. Run pudgypad cec status in a terminal to check requirements and pudgypad cec "
         "setup to test before enabling."),
    )),
    "Troubleshoot": ("inspect", "What went wrong?", (
        ("Receiver lights up, PC stays asleep",
         "Try the keyboard or power button. Review the device and its upstream flags in Customize → USB & receiver "
         "and check BIOS/UEFI wake support. A connection light alone cannot confirm Linux woke up."),
        ("PC awake, TV blank",
         "Check the TV input. Choose Check again and review TV refresh. Test TV refresh "
         "briefly blanks every display and can interrupt HDMI audio. If it works, check the "
         "receiver trigger and reconnect before your next Xbox/Guide/Home tap."),
        ("Picture back, Steam missing",
         "Check After resume, its status and the selected Steam client. "
         "Use System checks for missing software. New test report saves a private draft for "
         "you to review before sharing."),
        ("Research wake options and share a build",
         "Explore wake options has a copyable AI starting prompt for your exact motherboard, BIOS "
         "and network adapter, plus a physical remote power-button fallback. New system report "
         "creates a separate manual draft for network wake, USB power and wake, and individual "
         "HDMI-CEC actions. Record actual tests and needed changes; unknowns are useful. "
         "Review the file before sharing. Nothing is uploaded automatically."),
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
         "The Decky section checks its loader service and PudgyPad plugin files separately. "
         "Choose Check Decky when you need it, and use the installation guides if needed. A running service "
         "does not confirm Steam loaded the tab or plugin; check the Quick Access Menu too. "
         "Desktop package checks run without scanning optional Decky installations."),
    )),
}


class UserGuide:
    def __init__(self, app):
        self.app = app
        self.window = win = tk.Toplevel(app.root)
        win.title("User guide  ·  PudgyPad")
        win.transient(app.root)
        win.configure(bg=BG)
        scale = app.zoom.percent / 100
        width = min(round(810 * scale), win.winfo_screenwidth() - 48)
        height = min(round(610 * scale), win.winfo_screenheight() - 80)
        win.geometry(f"{width}x{height}")
        win.minsize(560, 380)
        win.bind("<Escape>", lambda _: win.destroy())
        self.viewport = ScrollablePage(win, padding=16, minimum=(760, 540))
        self.viewport.pack(fill="both", expand=True)
        body = self.viewport.content
        nav = ttk.Frame(body)
        nav.pack(side="left", fill="y", padx=(0, 16))
        ttk.Label(nav, text="USER GUIDE", foreground=MINT,
                  font=("sans", 11, "bold")).pack(anchor="w", pady=(12, 16))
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
        app.zoom.register_window(win, self.viewport, (760, 540))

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
        # At large zoom the sidebar can fill a small display. Start with the
        # selected topic visible; Tab still reaches the topic selector.
        (self.text if self.app.zoom.percent >= 200 else self.menu).focus_set()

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
