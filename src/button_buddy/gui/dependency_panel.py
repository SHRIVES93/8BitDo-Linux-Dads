"""Select features, review missing packages and authorize repairs."""
import subprocess
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .. import decky, dependencies
from .components import INK, PANEL, ScrollablePage, button, message, row


class DependencyPanel:
    """Show one package plan for the selected features before asking for approval."""

    def __init__(self, app, body):
        self.app = app
        self.pane = ScrollablePage(body)
        content = self.pane.content
        self.report = None
        self.package_plan_valid = False
        self.decky_report = None
        self.initialized = False
        ttk.Label(content, text="Set up system tools", font=("sans", 14, "bold")).pack(anchor="w")
        message(content, "Core tools and the desktop app are always checked. Choose the extra features "
                "you use. Clearing a selection never removes software.")
        choices = row(content)
        self.options = {}
        self.selected = {}
        for name, label in (("bluetooth", "Bluetooth"), ("usb", "USB tools"), ("display", "Plasma display")):
            self.selected[name] = tk.BooleanVar()
            option = ttk.Checkbutton(choices, text=label, variable=self.selected[name], command=self.reset)
            option.pack(side="left", padx=(0, 18))
            self.options[name] = option
        actions = row(content)
        self.check_btn = button(actions, "Check again", self.check)
        self.install_btn = button(actions, "Install missing packages", self.install, True)
        self.copy_btn = button(actions, "Copy terminal command", self.copy)
        self.summary = ScrolledText(content, height=5, bg=PANEL, fg=INK, relief="flat", padx=10,
                                    pady=10, font=("monospace", 10), wrap="word", state="disabled")
        self.summary.pack(fill="both", expand=True, pady=(8, 0))
        optional = ttk.Frame(content, padding=(0, 12, 0, 0))
        optional.pack(fill="both", expand=True)
        ttk.Label(optional, text="Optional: Button Buddy in Steam", font=("sans", 12, "bold")).pack(anchor="w")
        message(optional, "Decky adds Button Buddy to Steam. Desktop setup works without it.")
        links = row(optional)
        self.decky_check_btn = button(links, "Check Decky", self.check_decky)
        self.decky_guide_btn = button(links, "Decky install / recovery",
                                      lambda: self.open_guide(decky.DECKY_GUIDE_URL))
        self.plugin_guide_btn = button(links, "Button Buddy plugin guide",
                                       lambda: self.open_guide(decky.PLUGIN_GUIDE_URL))
        self.decky_summary = ScrolledText(optional, height=5, bg=PANEL, fg=INK, relief="flat",
                                          padx=10, pady=10, font=("sans", 10), wrap="word", state="disabled")
        self.decky_summary.pack(fill="both", expand=True)
        self.write_decky("Optional: choose Check Decky to inspect its loader and Button Buddy plugin. "
                         "This check is separate from desktop requirements.")
        self.reset()

    def open(self, feature=None):
        if not self.initialized:
            defaults = dependencies.features()
            for name, value in self.selected.items():
                value.set(name in defaults)
            self.initialized = True
        if feature in self.selected:
            self.selected[feature].set(True)
        self.check()

    def selection(self):
        return ("gui", *(name for name, value in self.selected.items() if value.get()))

    def write(self, text):
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("end", text)
        self.summary.configure(state="disabled")

    def write_decky(self, text):
        self.decky_summary.configure(state="normal")
        self.decky_summary.delete("1.0", "end")
        self.decky_summary.insert("end", text)
        self.decky_summary.configure(state="disabled")

    def reset(self, checking=False):
        self.report = None
        self.package_plan_valid = False
        self.install_btn.state(["disabled"])
        self.copy_btn.state(["disabled"])
        if checking:
            self.write("Checking your system for the selected tools…")
        else:
            self.write("Select Check again to review the packages for these features.")
            self.app.notice("Selection changed.")

    def check(self):
        if not self.app.busy:
            features = self.selection()
            self.reset(checking=True)
            self.run("Checking dependencies", lambda: dependencies.check(features))

    def check_decky(self):
        if not self.app.busy:
            self.run("Checking optional Decky integration")

    def open_guide(self, url):
        if self.app.busy:
            return

        def finish(opened):
            self.app.notice("Guide opened in your browser." if opened else "Copy the guide link from the Decky report.")

        self.app.run("Opening setup guide", lambda: webbrowser.open(url), finish)

    def install(self):
        if (self.app.busy or not self.package_plan_valid or not self.report
                or not self.report["can_install"] or not self.report["packages"]):
            return
        features = self.selection()
        packages = tuple(self.report["packages"])
        prompt = ("Install these packages from your system repositories?\n\n" + ", ".join(packages) +
                  "\n\nYour package manager may also install required dependencies. "
                  "Your desktop may ask you to authenticate.")
        if messagebox.askyesno("Install missing packages?", prompt, default="no", parent=self.app.root):
            self.run("Installing packages and checking again", lambda: dependencies.install(features, packages))

    def run(self, label, operation=None):
        # Lock the selection while the worker checks it or applies the confirmed plan.
        controls = [*self.options.values(), self.check_btn,
                    self.decky_check_btn, self.decky_guide_btn, self.plugin_guide_btn]
        for control in controls:
            control.state(["disabled"])
        self.install_btn.state(["disabled"])
        self.copy_btn.state(["disabled"])

        def work():
            if operation is None:
                try:
                    return None, decky.report()
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
                    return None, {"loader": "unknown", "plugin": "unknown", "plugin_version": None}
            try:
                return operation(), None
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                return exc, None

        def finish(result):
            report, optional = result
            for control in controls:
                control.state(["!disabled"])
            if operation is None:
                self.decky_report = optional
                self.write_decky(decky.describe(optional))
                self.update_actions()
                self.app.notice("Optional Decky check complete. Desktop requirements are unchanged.")
                return
            if isinstance(report, Exception):
                self.package_plan_valid = False
                if self.report and self.report["command"]:
                    self.copy_btn.state(["!disabled"])
                self.write(f"{report}\n\nCheck again before retrying.")
                self.app.notice("Dependency setup was interrupted.")
                return
            self.report = report
            self.package_plan_valid = True
            self.update_actions()
            self.write(report["summary"])
            self.app.notice("Selected dependencies are ready." if report["ready"] else "Review missing dependencies.")

        self.app.run(label, work, finish)

    def update_actions(self):
        report = self.report
        can_install = (self.package_plan_valid and report and not report["ready"]
                       and report["can_install"] and report["packages"])
        self.install_btn.state(["!disabled" if can_install else "disabled"])
        can_copy = report and report["command"] and not report["ready"]
        self.copy_btn.state(["!disabled" if can_copy else "disabled"])

    def copy(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.report["command"])
        self.app.notice("Command copied. Review it in a terminal before running it.")
