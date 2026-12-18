"""Desktop frontend. Long-running commands use one worker, never the Tk thread."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .. import APP_NAME, ROOT, VERSION, config, doctor
from .. import power_on as power_on_check
from .commands import command
from .components import BG, CYAN, INK, MINT, MUTED, PANEL, WARN, ScrollablePage, button, message, row
from .dependency_panel import DependencyPanel
from .devices import DevicePages
from .mascot import portraits
from .controllers import ControllerHome
from .settings import DISPLAY_ACTIONS, DISPLAY_KEYS, REFRESH_NOTICE, ResumePage
from .shortcut_wizard import ShortcutWizard
from .user_guide import UserGuide
from .wake_research import WakeResearch
from .zoom import DesktopZoom


class App(DevicePages, ResumePage):
    def __init__(self, root, worker):
        self.root, self.worker = root, worker
        self.busy = False
        root.title(APP_NAME)
        root.configure(bg=BG)
        root.minsize(760, 610)
        root.geometry("900x690")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=INK, fieldbackground=PANEL,
                        bordercolor=BG, darkcolor=BG, lightcolor=BG, font=("sans", 11))
        style.configure("TButton", background="#2a3242", padding=(12, 8))
        style.map("TButton", background=[("active", "#35455f")])
        style.configure("Primary.TButton", background="#a6c5ff", foreground="#14243b")
        style.map("Primary.TButton", background=[("active", "#c4d8ff")])
        style.configure("Card.TButton", background=PANEL, padding=14, wraplength=270, anchor="center")
        style.configure("Selected.Card.TButton", background="#2c4564", bordercolor="#a6c5ff")
        style.configure("Card.TFrame", background=PANEL)
        style.configure("TNotebook.Tab", padding=(12, 9), foreground=MUTED)
        style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", CYAN)])
        style.configure("Treeview", background=PANEL, rowheight=31)
        style.configure("Treeview.Heading", background="#253239", foreground=MUTED, padding=5)
        style.map("Treeview", background=[("selected", "#0f6468")])
        style.map("TCheckbutton", background=[("active", BG)])
        for widget in ("TEntry", "TCombobox", "TSpinbox"):
            style.configure(widget, padding=5, insertcolor=INK, arrowcolor=INK, background=PANEL)
            style.map(widget, fieldbackground=[("readonly", PANEL)], foreground=[("readonly", INK)])
        self.zoom = DesktopZoom(root, style)
        body = self.zoom.body
        header = row(body)
        image_path = ROOT / "assets/8bitdo-linux-icon.png"
        self.icon = tk.PhotoImage(file=str(image_path))
        root.iconphoto(True, self.icon)
        self.poses = portraits(root)
        self.zoom.register_images(self.poses.values())
        self.small = self.poses["family"]
        ttk.Label(header, image=self.small).pack(side="left")
        title = ttk.Frame(header)
        title.pack(side="left", padx=12)
        ttk.Label(title, text=APP_NAME, foreground=INK,
                  font=("sans", 19, "bold")).pack(anchor="w")
        ttk.Label(title, text="Less tinkering. More gaming.", foreground=MUTED,
                  font=("sans", 10)).pack(anchor="w")
        ttk.Label(title, text=f"Preview {VERSION}", foreground=MUTED,
                  font=("sans", 9)).pack(anchor="w")
        self.user_guide = None
        self.guide_btn = ttk.Button(header, text="User guide   F1", command=self.show_guide)
        self.guide_btn.pack(side="right")
        root.bind("<F1>", self.show_guide)
        self.status = ttk.Label(body, foreground=MINT, wraplength=680, padding=(0, 8))
        self.status.pack(side="bottom", fill="x")
        self.hub = ttk.Notebook(body)
        self.hub.pack(expand=True, fill="both")
        self.home = ttk.Frame(self.hub, padding=(12, 10))
        self.customize = ttk.Frame(self.hub)
        self.help = ttk.Frame(self.hub)
        for pane, name in ((self.home, "Home"), (self.customize, "Customize"),
                           (self.help, "Troubleshoot")):
            self.hub.add(pane, text=name)
        self.tabs = ttk.Notebook(self.customize)
        self.tabs.pack(expand=True, fill="both")
        self.pages = {}
        self.usb_page()
        self.bluetooth_page()
        self.options_page()
        self.recovery_page()
        self.shortcut_wizard = ShortcutWizard(self)
        self.controllers = ControllerHome(self)
        self.quick = self.controllers.quick
        self.help_page()
        self.hub.bind("<<NotebookTabChanged>>", self.section_changed)
        self.zoom.install(header)

    def show_guide(self, _event=None):
        if self.hub.select() == str(self.customize):
            topic = self.tabs.tab("current", "text")
        elif self.hub.select() == str(self.help) and self.help_tabs.select() == str(self.setup.pane):
            topic = "System checks"
        else:
            topic = self.hub.tab("current", "text")
        if self.user_guide is None or not self.user_guide.window.winfo_exists():
            self.user_guide = UserGuide(self)
        self.user_guide.show(topic)

    def section_changed(self, _event=None):
        if self.busy or self.worker is None:
            return
        active = self.hub.select()
        if active == str(self.home):
            self.controllers.check()
        elif active == str(self.customize):
            self.tab_changed(None)
        elif active == str(self.help):
            self.help_changed()

    def open_settings(self, name):
        if self.busy:
            self.root.bell()
            return
        self.hub.select(self.customize)
        self.tabs.select(self.pages[name])

    def help_page(self):
        self.help_tabs = ttk.Notebook(self.help)
        self.help_tabs.pack(expand=True, fill="both")
        self.overview = ttk.Frame(self.help_tabs, padding=(12, 10))
        self.help_tabs.add(self.overview, text="Overview")
        self.setup = DependencyPanel(self, self.help_tabs)
        self.help_tabs.add(self.setup.pane, text="System checks")
        self.help_tabs.bind("<<NotebookTabChanged>>", self.help_changed)
        header = row(self.overview)
        ttk.Label(header, image=self.poses["inspect"]).pack(side="left", padx=(0, 12))
        ttk.Label(header, text="Let’s get you back in the game.",
                  font=("sans", 14, "bold")).pack(side="left")
        bar = row(self.overview)
        button(bar, "Check again", self.diagnose, True)
        button(bar, "System checks", self.open_system_checks)
        button(bar, "Test TV refresh", self.test_refresh)
        button(bar, "New test report", self.new_report)
        button(row(self.overview), "Explore wake options", self.open_wake_research)
        self.fixes = row(self.overview)
        self.health = ScrolledText(self.overview, bg=PANEL, fg=INK, height=9, relief="flat",
                                   padx=12, pady=10, wrap="word", state="disabled")
        self.health.pack(fill="both", expand=True)

    def help_changed(self, _event=None):
        if self.busy or self.worker is None or self.hub.select() != str(self.help):
            return
        if self.help_tabs.select() == str(self.setup.pane):
            self.setup.open()
        else:
            self.diagnose()

    def open_troubleshoot(self):
        if self.busy:
            self.root.bell()
            return
        self.hub.select(self.help)
        self.help_tabs.select(self.overview)

    def open_system_checks(self, feature=None):
        if self.busy:
            self.root.bell()
            return
        self.hub.select(self.help)
        self.help_tabs.select(self.setup.pane)
        self.setup.open(feature)

    def new_report(self):
        if self.busy:
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Create a private draft",
                                            initialfile="controller-test.json", defaultextension=".json")
        if path:
            self.run("Creating private draft", lambda: command("hardware", "new", path),
                     lambda _: self.notice("Draft saved locally. Fill in both trials and review before sharing."))

    def open_wake_research(self):
        if self.busy:
            self.root.bell()
            return
        window = getattr(self, "wake_research_window", None)
        if window is None or not window.window.winfo_exists():
            window = self.wake_research_window = WakeResearch(self)
        window.show()

    def repair(self, target):
        if self.busy:
            return
        if target == "Home":
            self.hub.select(self.home)
        elif target in ("bluetooth", "display"):
            self.open_system_checks(target)
        else:
            # Older doctor clients use the former service-page destination.
            self.open_settings("After resume" if target == "Service" else target)

    def diagnose(self):
        if self.busy:
            return
        for child in self.fixes.winfo_children():
            child.destroy()

        def show(data):
            for label, target in list(doctor.repairs(data))[:2]:
                button(self.fixes, label, lambda name=target: self.repair(name))
            details = [
                f"{data['distribution']}   /   {data['desktop']}   /   {data['session']}",
                f"TV refresh   {data['watcher']}     •     Resume listener   {data['listener']}",
                *[f"{pad['id']}   ·   {'gamepad ready' if pad['gamepad'] else 'no input'}"
                  f"   ·   wake {pad['wake']}" for pad in data["usb"] or ()],
                "", *(data["guidance"] or ["Local checks complete. Test the controller separately."])]
            if data.get("power_on"):
                details.extend(("", power_on_check.describe(data["power_on"])))
            self.health.configure(state="normal")
            self.health.delete("1.0", "end")
            self.health.insert("end", "\n".join(details))
            self.health.configure(state="disabled")
            self.notice("Local checks complete. No settings changed.")
        self.run("Checking your setup", lambda: doctor.report(include_decky=False), show)

    def page(self, title):
        pane = ScrollablePage(self.tabs)
        self.tabs.add(pane, text=title)
        self.pages[title] = pane
        return pane.content

    def notice(self, text):
        self.status.configure(text=text, foreground=MINT)

    def run(self, label, work, done):
        if self.busy:
            self.root.bell()
            return
        self.busy = True
        if hasattr(self, "controllers"):
            self.controllers.navigation()
        for notebook in (self.hub, self.tabs, self.help_tabs):
            for tab in notebook.tabs():
                if tab != notebook.select():
                    notebook.tab(tab, state="disabled")
        self.notice(label + "…")
        self.root.configure(cursor="watch")
        future = self.worker.submit(work)

        def finish():
            if not future.done():
                self.root.after(100, finish)
                return
            self.busy = False
            for notebook in (self.hub, self.tabs, self.help_tabs):
                for tab in notebook.tabs():
                    notebook.tab(tab, state="normal")
            self.root.configure(cursor="")
            self.notice("Ready")
            try:
                done(future.result())
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
                self.status.configure(text="Action failed", foreground=WARN)
                messagebox.showerror(APP_NAME, str(exc), parent=self.root)
            finally:
                if hasattr(self, "controllers"):
                    self.controllers.navigation()

        self.root.after(100, finish)

    def try_suspend(self):
        if self.busy or not messagebox.askyesno(
                "Suspend this PC now?",
                "Save your game first. Have a keyboard or the power button handy. "
                "With a USB receiver, turn the controller off now and leave the receiver plugged in. "
                "With PC Bluetooth, stay connected until the PC sleeps, then turn the controller off if needed. "
                "After 15 seconds asleep (20 for a docked Pro 3), turn the wireless controller back on. "
                "A controller can reconnect without waking Linux.",
                default="no", parent=self.root):
            return False
        self.run("Requesting suspend", lambda: subprocess.run(
            ["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL),
            lambda _: self.notice("Suspend requested. Check the TV and audio after resume."))
        return True

    def test_refresh(self):
        if self.busy or not messagebox.askyesno("Test screen refresh?", REFRESH_NOTICE, default="no", parent=self.root):
            return False
        self.run("Refreshing screens", lambda: command("display", "refresh", "--apply"),
                 lambda _: self.notice("Requested screen power on. Settings have not been changed."))
        return True

    def recovery_page(self):
        pane = self.page("Recovery")
        bar = row(pane)
        button(bar, "Save setup for login", lambda: self.recovery_action("enable"), True)
        button(bar, "Repair now", lambda: self.recovery_action("restore"))
        button(bar, "Turn off login repair", lambda: self.recovery_action("disable"))
        button(bar, "Check status", lambda: self.recovery_action("status"))
        message(pane, "Login repair restores saved preferences, enabled services and the TV shortcut. "
                "It never runs your resume actions.")
        self.logs = ScrolledText(pane, height=6, bg=PANEL, fg=INK, relief="flat", padx=10,
                                 pady=10, font=("monospace", 10), wrap="word")
        self.logs.pack(fill="both", expand=True)
        self.logs.configure(state="disabled")
        self.tabs.bind("<<NotebookTabChanged>>", self.tab_changed)

    def tab_changed(self, _event):
        if self.busy or self.worker is None or self.hub.select() != str(self.customize):
            return
        active = self.tabs.tab("current", "text")
        if active == "USB & receiver" and not self.usb_data:
            self.scan_usb()
        elif active == "After resume":
            self.check_resume_status()
        elif active == "Recovery":
            self.recovery_action("status")
        elif active == "Shortcut" and self.shortcut_wizard.step == 0:
            self.shortcut_wizard.check()

    def recovery_action(self, action):
        if self.busy:
            return
        if action == "enable" and not messagebox.askyesno(
                "Save this setup for login?",
                "Replace the saved login copy with current preferences, enabled services and the "
                "PudgyPad shortcut? Login repair can undo later edits made outside this app.",
                parent=self.root):
            return
        if action == "restore" and not messagebox.askyesno(
                "Restore saved settings?", "Reapply your saved setup now? Changes to the settings file "
                "will be backed up first.", default="no", parent=self.root):
            return

        def show(text):
            if action == "restore":
                self.set_settings(*config.snapshot())
            self.logs.configure(state="normal")
            self.logs.delete("1.0", "end")
            self.logs.insert("end", text)
            self.logs.configure(state="disabled")

        self.run("Checking login repair" if action == "status" else "Updating login repair",
                 lambda: command("startup", action), show)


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
