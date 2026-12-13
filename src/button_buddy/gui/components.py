"""Shared controls and colors for the desktop app."""
import tkinter as tk
from tkinter import ttk

BG = "#101619"
PANEL = "#192328"
INK = "#edf6f6"
MUTED = "#adc0c4"
MINT = "#49efb7"
CYAN = "#53ddef"
WARN = "#ffbc6c"


class ScrollablePage(ttk.Frame):
    """Keep settings reachable in smaller windows, including keyboard navigation."""

    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, width=1, height=1)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(fill="both", expand=True)
        self.content = ttk.Frame(self.canvas, padding=(12, 10))
        self.window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.content.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        root = self.winfo_toplevel()
        root.bind("<FocusIn>", self._focus, add="+")
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            root.bind(event, self._wheel, add="+")

    def _contains(self, widget):
        return str(widget).startswith(str(self.content) + ".")

    def _focus(self, event):
        if self._contains(event.widget):
            self.after_idle(lambda: self.reveal(event.widget))

    def reveal(self, widget):
        if not widget.winfo_exists() or not widget.winfo_ismapped():
            return
        top = widget.winfo_rooty() - self.content.winfo_rooty()
        bottom = top + widget.winfo_height()
        visible = self.canvas.canvasy(0)
        height = self.canvas.winfo_height()
        if top < visible:
            offset = top - 8
        elif bottom > visible + height:
            offset = bottom - height + 8
        else:
            return
        self.canvas.yview_moveto(max(0, offset) / max(1, self.content.winfo_height()))

    def _wheel(self, event):
        if not self._contains(event.widget) or event.widget.winfo_class() in (
                "Text", "Listbox", "Treeview", "Scrollbar", "TScrollbar", "TCombobox", "TSpinbox"):
            return
        if self.content.winfo_height() <= self.canvas.winfo_height():
            return
        direction = -1 if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0 else 1
        self.canvas.yview_scroll(direction * 3, "units")
        return "break"


def checkbox(parent, label, variable):
    return ttk.Checkbutton(parent, text=label, variable=variable, onvalue="1", offvalue="0")


def row(parent):
    box = ttk.Frame(parent)
    box.pack(fill="x", pady=5)
    return box


def button(parent, label, action, primary=False):
    item = ttk.Button(parent, text=label, command=action,
                      style="Primary.TButton" if primary else "TButton")
    item.pack(side="left", padx=(0, 8))
    return item


def message(parent, text, color=MUTED):
    label = ttk.Label(parent, text=text, foreground=color, wraplength=690, justify="left")
    label.pack(fill="x", anchor="w", pady=(5, 8))
    label.bind("<Configure>", lambda event: label.configure(wraplength=max(160, event.width - 4)))


def table(parent, columns, height):
    tree = ttk.Treeview(parent, show="headings", selectmode="browse",
                        columns=[k for k, _, _ in columns], height=height)
    for key, label, width in columns:
        tree.heading(key, text=label)
        tree.column(key, width=width, minwidth=54)
    scroll = ttk.Scrollbar(parent, command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    return tree
