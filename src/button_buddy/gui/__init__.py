"""Desktop frontend. Long-running commands use one worker, never the Tk thread."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .. import APP_NAME, PROJECT, ROOT, VERSION, config, doctor
from .commands import command
from .components import BG, CYAN, INK, MINT, MUTED, PANEL, WARN, button, message, row
from .dependency_panel import DependencyPanel
from .devices import DevicePages
from .guide import SetupGuide
from .mascot import portraits
from .settings import DISPLAY_ACTIONS, DISPLAY_KEYS, REFRESH_NOTICE, ResumePage
from .shortcut_wizard import ShortcutWizard
from .user_guide import UserGuide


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
        style.configure("TButton", background="#27383f", padding=(12, 8))
        style.map("TButton", background=[("active", "#40545e")])
        style.configure("Primary.TButton", background=MINT, foreground="#052a25")
        style.map("Primary.TButton", background=[("active", "#8bfad4")])
        style.configure("TNotebook.Tab", padding=(12, 9), foreground=MUTED)
        style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", CYAN)])
        style.configure("Treeview", background=PANEL, rowheight=31)
        style.configure("Treeview.Heading", background="#253239", foreground=MUTED, padding=5)
        style.map("Treeview", background=[("selected", "#0f6468")])
        style.map("TCheckbutton", background=[("active", BG)])
        for widget in ("TEntry", "TCombobox", "TSpinbox"):
            style.configure(widget, padding=5, insertcolor=INK, arrowcolor=INK, background=PANEL)
            style.map(widget, fieldbackground=[("readonly", PANEL)], foreground=[("readonly", INK)])
        body = ttk.Frame(root, padding=(20, 10))
        body.pack(fill="both", expand=True)
        header = row(body)
        image_path = ROOT / "assets/8bitdo-linux-icon.png"
        self.icon = tk.PhotoImage(file=str(image_path))
        root.iconphoto(True, self.icon)
        self.poses = portraits(root)
        self.small = self.poses["family"]
        ttk.Label(header, image=self.small).pack(side="left")
        title = ttk.Frame(header)
        title.pack(side="left", padx=12)
        ttk.Label(title, text=APP_NAME, foreground="#fff1d6",
                  font=("monospace", 19, "bold")).pack(anchor="w")
        ttk.Label(title, text=PROJECT, foreground=CYAN,
                  font=("monospace", 10, "bold")).pack(anchor="w")
        ttk.Label(title, text=f"v{VERSION}   PREVIEW", foreground=MINT,
                  font=("monospace", 9)).pack(anchor="w")
        self.user_guide = None
        self.guide_btn = ttk.Button(header, text="User guide   F1", command=self.show_guide)
        self.guide_btn.pack(side="right")
        root.bind("<F1>", self.show_guide)
        self.deps_btn = ttk.Button(header, text="Dependencies", command=self.toggle_dependencies)
        self.deps_btn.pack(side="right", padx=12)
        self.status = ttk.Label(body, foreground=MINT, wraplength=680, padding=(0, 8))
        self.status.pack(side="bottom", fill="x")
        self.hub = ttk.Notebook(body)
        self.hub.pack(expand=True, fill="both")
        self.home = ttk.Frame(self.hub, padding=(12, 10))
        self.customize = ttk.Frame(self.hub)
        self.help = ttk.Frame(self.hub, padding=(12, 10))
        for pane, name in ((self.home, "Home"), (self.customize, "Customize"),
                           (self.help, "Troubleshoot")):
            self.hub.add(pane, text=name)
        self.tabs = ttk.Notebook(self.customize)
        self.tabs.pack(expand=True, fill="both")
        self.pages = {}
        self.usb_page()
        self.bluetooth_page()
        self.options_page()
        self.service_page()
        self.shortcut_wizard = ShortcutWizard(self)
        self.setup = DependencyPanel(self, body)
        self.guide = SetupGuide(self)
        self.help_page()
        self.hub.bind("<<NotebookTabChanged>>", self.section_changed)

    def show_guide(self, _event=None):
        if self.setup.pane.winfo_manager():
            topic = "Dependencies"
        elif self.hub.select() == str(self.customize):
            topic = self.tabs.tab("current", "text")
        else:
            topic = self.hub.tab("current", "text")
        if self.user_guide is None or not self.user_guide.window.winfo_exists():
            self.user_guide = UserGuide(self)
        self.user_guide.show(topic)

    def section_changed(self, _event=None):
        if self.busy or self.worker is None:
            return
        active = self.hub.select()
        if active == str(self.home) and self.guide.quick.pane.winfo_manager():
            self.guide.quick.check()
        elif active == str(self.customize):
            self.tab_changed(None)
        elif active == str(self.help):
            self.diagnose()

    def open_settings(self, name):
        if self.busy:
            self.root.bell()
            return
        self.hub.select(self.customize)
        self.tabs.select(self.pages[name])

    def help_page(self):
        header = row(self.help)
        ttk.Label(header, image=self.poses["inspect"]).pack(side="left", padx=(0, 12))
        ttk.Label(header, text="Let’s get you back in the game.",
                  font=("sans", 14, "bold")).pack(side="left")
        bar = row(self.help)
        button(bar, "Check again", self.diagnose, True)
        button(bar, "Check tools", self.toggle_dependencies)
        button(bar, "Test TV refresh", self.test_refresh)
        button(bar, "New test report", self.new_report)
        self.fixes = row(self.help)
        self.health = ScrolledText(self.help, bg=PANEL, fg=INK, height=9, relief="flat",
                                   padx=12, pady=10, wrap="word", state="disabled")
        self.health.pack(fill="both", expand=True)

    def new_report(self):
        if self.busy:
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Create a private draft",
                                            initialfile="controller-test.json", defaultextension=".json")
        if path:
            self.run("Creating private draft", lambda: command("hardware", "new", path),
                     lambda _: self.notice("Draft saved locally. Fill in both trials and review before sharing."))

    def repair(self, target):
        if self.busy:
            return
        if target == "Home":
            self.guide.walkthrough.pack_forget()
            self.guide.quick.pane.pack(fill="both", expand=True)
            self.hub.select(self.home)
        elif target in ("bluetooth", "display"):
            self.toggle_dependencies(target)
        else:
            self.open_settings(target)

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
                "", *(data["guidance"] or ["Checks passed. Try the controller with the PC awake."])]
            self.health.configure(state="normal")
            self.health.delete("1.0", "end")
            self.health.insert("end", "\n".join(details))
            self.health.configure(state="disabled")
            self.notice("Local checks complete. No settings changed.")
        self.run("Checking your setup", doctor.report, show)

    def toggle_dependencies(self, feature=None, *, refresh=True):
        if self.busy:
            self.root.bell()
            return
        if self.setup.pane.winfo_manager():
            self.setup.pane.pack_forget()
            self.hub.pack(expand=True, fill="both")
            self.deps_btn.configure(text="Dependencies")
            self.notice("Ready")
            if refresh:
                self.section_changed()
        else:
            self.hub.pack_forget()
            self.deps_btn.configure(text="Back to app")
            self.setup.open(feature)

    def page(self, title):
        pane = ttk.Frame(self.tabs, padding=(12, 10))
        self.tabs.add(pane, text=title)
        self.pages[title] = pane
        return pane

    def notice(self, text):
        self.status.configure(text=text, foreground=MINT)

    def run(self, label, work, done):
        if self.busy:
            self.root.bell()
            return
        self.busy = True
        for idx in range(3):
            if idx != self.hub.index("current"):
                self.hub.tab(idx, state="disabled")
        self.notice(label + "…")
        self.root.configure(cursor="watch")
        future = self.worker.submit(work)

        def finish():
            if not future.done():
                self.root.after(100, finish)
                return
            self.busy = False
            for idx in range(3):
                self.hub.tab(idx, state="normal")
            self.root.configure(cursor="")
            self.notice("Ready")
            try:
                done(future.result())
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
                self.status.configure(text="Action failed", foreground=WARN)
                messagebox.showerror(APP_NAME, str(exc), parent=self.root)

        self.root.after(100, finish)

    def try_suspend(self):
        if self.busy or not messagebox.askyesno(
                "Suspend this PC now?",
                "Save your game first. Have a keyboard or the power button handy. "
                "Your receiver may reconnect without waking Linux.",
                default="no", parent=self.root):
            return
        self.run("Requesting suspend", lambda: subprocess.run(
            ["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL),
            lambda _: self.notice("Suspend requested. Check the TV and audio after resume."))

    def test_refresh(self):
        if messagebox.askyesno("Test screen refresh?", REFRESH_NOTICE, default="no", parent=self.root):
            self.run("Refreshing screens", lambda: command("display", "refresh", "--apply"),
                     lambda _: self.notice("Requested screen power on. Settings have not been changed."))

    def service_page(self):
        pane = self.page("Service")
        bar = row(pane)
        button(bar, "Status", lambda: self.service_action("status"), True)
        button(bar, "Enable at login", lambda: self.service_action("enable"))
        button(bar, "Disable", lambda: self.service_action("disable"))
        button(bar, "Run saved actions", lambda: self.service_action("resume"))
        message(pane, "Enabling starts the listener now and at login. Only the features you use need their optional tools.")
        bar = row(pane)
        button(bar, "Save for login", lambda: self.service_action("startup enable"))
        button(bar, "Repair now", lambda: self.service_action("startup restore"))
        button(bar, "Turn off login repair", lambda: self.service_action("startup disable"))
        message(pane, "Login repair restores saved preferences, enabled services and the TV shortcut. "
                "It never runs your resume actions.")
        self.logs = ScrolledText(pane, height=6, bg=PANEL, fg=INK, relief="flat", padx=10,
                                 pady=10, font=("monospace", 10), wrap="word")
        self.logs.pack(fill="both", expand=True)
        self.logs.configure(state="disabled")
        self.tabs.bind("<<NotebookTabChanged>>", self.tab_changed)

    def tab_changed(self, _event):
        if self.busy or self.hub.select() != str(self.customize):
            return
        active = self.tabs.index("current")
        if active == 0 and not self.usb_data and self.worker is not None:
            self.scan_usb()
        elif active == 3:
            self.service_action("status")
        elif active == 4 and self.shortcut_wizard.step == 0:
            self.shortcut_wizard.check()


    def service_action(self, action):
        if action == "resume":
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

        if action == "startup enable" and not messagebox.askyesno(
                "Save this setup for login?",
                "Replace the saved login copy with current preferences, enabled services and the "
                "Button Buddy shortcut? Login repair can undo later edits made outside this app.",
                parent=self.root):
            return
        if action == "startup restore" and not messagebox.askyesno(
                "Restore saved settings?", "Reapply your saved setup now? Changes to the settings file "
                "will be backed up first.", default="no", parent=self.root):
            return

        def work():
            if action.startswith("startup "):
                return command(*action.split())
            if action == "status":
                return command("startup", "status") + "\n" + command("status")
            result = command(action)
            if action in ("enable", "disable"):
                return command("status")
            return result or "No resume actions enabled."

        def show(text):
            if action == "startup restore":
                for key, value in config.load().items():
                    self.values[key].set(value)
                flags = tuple(self.values[k].get() for k in DISPLAY_KEYS)
                self.action.set(next(name for name, options in DISPLAY_ACTIONS.items() if options == flags))
                self.display_options()
            self.logs.configure(state="normal")
            self.logs.delete("1.0", "end")
            self.logs.insert("end", text)
            self.logs.configure(state="disabled")

        self.run("Working on " + action, work, show)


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
