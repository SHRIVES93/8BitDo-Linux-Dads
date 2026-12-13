"""Shared controls and colors for the desktop app."""
from tkinter import ttk

BG = "#101619"
PANEL = "#192328"
INK = "#edf6f6"
MUTED = "#adc0c4"
MINT = "#49efb7"
CYAN = "#53ddef"
WARN = "#ffbc6c"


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
    ttk.Label(parent, text=text, foreground=color, wraplength=690,
              justify="left").pack(anchor="w", pady=(5, 8))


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
