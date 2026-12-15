"""Copyable wake research and private manual report drafts, without probing."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
import webbrowser

from .. import VERSION, system_report, wake_research
from .components import BG, CYAN, INK, MUTED, PANEL, ScrollablePage, button, row
from .power_on import _label


class WakeResearch:
    def __init__(self, app):
        self.app = app
        self.data = wake_research.guide()
        self.window = win = tk.Toplevel(app.root)
        win.title("Explore wake options · Button Buddy ’95")
        win.transient(app.root)
        win.configure(bg=BG)
        scale = app.zoom.percent / 100
        width = min(round(820 * scale), win.winfo_screenwidth() - 48)
        height = min(round(680 * scale), win.winfo_screenheight() - 80)
        win.geometry(f"{width}x{height}")
        win.minsize(560, 400)
        win.bind("<Escape>", lambda _: win.destroy())
        self.viewport = ScrollablePage(win, padding=16, minimum=(760, 620))
        self.viewport.pack(fill="both", expand=True)
        body = self.viewport.content
        _label(body, "Explore wake options", CYAN)
        _label(body, "Use this starting prompt with an AI model of your choice. It asks for your exact "
               "hardware and manufacturer guidance, then separates packet delivery from actual wake. "
               "Copying it includes no detected system details and sends nothing to an AI service.")
        self.prompt = ScrolledText(body, bg=PANEL, fg=INK, wrap="word", font=("sans", 11),
                                   width=40, height=13, relief="flat", padx=12, pady=10,
                                   takefocus=True)
        self.prompt.pack(fill="both", expand=True, pady=(4, 8))
        self.prompt.insert("1.0", self.data["prompt"])
        self.prompt.configure(state="disabled")
        self.prompt.bind("<Tab>", lambda event: self._focus(event.widget.tk_focusNext()))
        self.prompt.bind("<Shift-Tab>", lambda event: self._focus(event.widget.tk_focusPrev()))
        self.copy_button = button(row(body), "Copy AI prompt", self.copy_prompt, True)
        _label(body, "Share what your whole system can do", CYAN)
        _label(body, "Create a separate system report draft, fill it in with a text editor and review it "
               "before sharing. Record exact models, sleep and shutdown results, USB power and wake, "
               "and each HDMI-CEC action. Include BIOS or OS changes and extra hardware. "
               "Every result starts as not tested; failed and partial results are useful too.")
        self.report_button = button(row(body), "New system report", self.new_report)
        button(row(body), "How to contribute results", lambda: self.open_link("contribution_url"))
        _label(body, "A physical button is another option", CYAN)
        _label(body, "A compatible remote receiver can press the motherboard’s power-switch contacts. "
               "Check its header connection, standby power and range through your room’s walls or floor. "
               "The guide explains this fallback for a basement PC connected to a living-room TV.")
        button(row(body), "Read the wake and remote-button guide", lambda: self.open_link("documentation_url"))
        self.status = _label(body, "Nothing is uploaded automatically.", MUTED)
        button(row(body), "Close   Esc", win.destroy)
        app.zoom.register_window(win, self.viewport, (760, 620))

    @staticmethod
    def _focus(widget):
        widget.focus_set()
        return "break"

    def show(self):
        self.window.deiconify()
        self.window.lift()
        self.copy_button.focus_set()

    def copy_prompt(self):
        try:
            self.window.clipboard_clear()
            self.window.clipboard_append(self.data["prompt"])
        except tk.TclError:
            self.prompt.tag_add("sel", "1.0", "end-1c")
            self.prompt.focus_set()
            self.status.configure(text="Clipboard unavailable. Select the prompt above and copy it manually.")
        else:
            self.status.configure(text="Prompt copied. Paste it into your chosen AI; review details before sharing.")

    def new_report(self):
        path = filedialog.asksaveasfilename(
            parent=self.window, title="Create a private system report draft",
            initialfile="button-buddy-system-report.json", defaultextension=".json",
        )
        if not path:
            return
        try:
            system_report.write_draft(path, VERSION)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not create report", str(exc), parent=self.window)
        else:
            self.status.configure(text="Draft saved locally. Fill it in, review private details, then share it yourself.")

    def open_link(self, key):
        url = self.data[key]
        try:
            opened = webbrowser.open(url)
        except webbrowser.Error:
            opened = False
        if not opened:
            self.status.configure(text="Open this guide in your browser: " + url)
