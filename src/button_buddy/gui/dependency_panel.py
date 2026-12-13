"""Select features, review missing packages and authorize repairs."""
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .. import dependencies
from .components import INK, PANEL, button, message, row


class DependencyPanel:
    """Show one package plan for the selected features before asking for approval."""

    def __init__(self, app, body):
        self.app = app
        self.pane = ttk.Frame(body, padding=(12, 10))
        self.report = None
        ttk.Label(self.pane, text="Set up system tools", font=("sans", 14, "bold")).pack(anchor="w")
        message(self.pane, "Core tools and the desktop app are always checked. Choose the extra features "
                "you use. Clearing a selection never removes software.")
        choices = row(self.pane)
        self.options = {}
        self.selected = {}
        for name, label in (("bluetooth", "Bluetooth"), ("usb", "USB tools"), ("display", "Plasma display")):
            self.selected[name] = tk.BooleanVar()
            option = ttk.Checkbutton(choices, text=label, variable=self.selected[name], command=self.reset)
            option.pack(side="left", padx=(0, 18))
            self.options[name] = option
        actions = row(self.pane)
        self.check_btn = button(actions, "Check again", self.check)
        self.install_btn = button(actions, "Install missing packages", self.install, True)
        self.copy_btn = button(actions, "Copy terminal command", self.copy)
        self.summary = ScrolledText(self.pane, height=10, bg=PANEL, fg=INK, relief="flat", padx=10,
                                    pady=10, font=("monospace", 10), wrap="word", state="disabled")
        self.summary.pack(fill="both", expand=True, pady=(8, 0))

    def open(self, feature=None):
        defaults = dependencies.features()
        for name, value in self.selected.items():
            value.set(name in defaults or name == feature)
        self.pane.pack(expand=True, fill="both")
        self.check()

    def selection(self):
        return ("gui", *(name for name, value in self.selected.items() if value.get()))

    def write(self, text):
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("end", text)
        self.summary.configure(state="disabled")

    def reset(self, checking=False):
        self.report = None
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

    def install(self):
        if self.app.busy or not self.report or not self.report["can_install"] or not self.report["packages"]:
            return
        features = self.selection()
        packages = tuple(self.report["packages"])
        prompt = ("Install these packages from your system repositories?\n\n" + ", ".join(packages) +
                  "\n\nYour package manager may also install required dependencies. "
                  "Your desktop may ask you to authenticate.")
        if messagebox.askyesno("Install missing packages?", prompt, default="no", parent=self.app.root):
            self.run("Installing packages and checking again", lambda: dependencies.install(features, packages))

    def run(self, label, operation):
        # Lock the selection while the worker checks it or applies the confirmed plan.
        controls = [*self.options.values(), self.check_btn, self.app.deps_btn]
        for control in controls:
            control.state(["disabled"])
        self.install_btn.state(["disabled"])
        self.copy_btn.state(["disabled"])

        def work():
            try:
                return operation()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                return exc

        def finish(report):
            for control in controls:
                control.state(["!disabled"])
            if isinstance(report, Exception):
                if self.report and self.report["command"]:
                    self.copy_btn.state(["!disabled"])
                self.write(f"{report}\n\nCheck again before retrying.")
                self.app.notice("Dependency setup was interrupted.")
                return
            self.report = report
            can_install = not report["ready"] and report["can_install"] and report["packages"]
            self.install_btn.state(["!disabled" if can_install else "disabled"])
            self.copy_btn.state(["!disabled" if report["command"] and not report["ready"] else "disabled"])
            self.write(report["summary"])
            self.app.notice("Selected dependencies are ready." if report["ready"] else "Review missing dependencies.")

        self.app.run(label, work, finish)

    def copy(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.report["command"])
        self.app.notice("Command copied. Review it in a terminal before running it.")
