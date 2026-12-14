"""Scale the existing desktop widgets without discarding form state."""
import tkinter as tk
from tkinter import font, ttk

from .components import BG


def tv_percent(height, pixels_per_point):
    # Account for desktops that already apply a high DPI scale.
    return max(125, min(300, 25 * round(height / (135 * pixels_per_point))))


class DesktopZoom:
    def __init__(self, root, style):
        self.root = root
        self.style = style
        self.tv = tv_percent(root.winfo_screenheight(), float(root.tk.call("tk", "scaling")))
        self.percent = 100
        self.originals = []
        # Tk creates and caches each popup Listbox outside the widget walk.
        # A named font updates both existing and future dropdown rows.
        self.dropdown_font = font.Font(root=root, family="sans", size=11)
        root.option_add("*TCombobox*Listbox.font", str(self.dropdown_font))
        self.canvas = tk.Canvas(root, background=BG, highlightthickness=0)
        self.x = ttk.Scrollbar(root, orient="horizontal", command=self.canvas.xview)
        self.y = ttk.Scrollbar(root, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.x.set, yscrollcommand=self.y.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        root.rowconfigure(0, weight=1)
        root.columnconfigure(0, weight=1)
        self.body = ttk.Frame(self.canvas, padding=(20, 10))
        self.item = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.canvas.bind("<Configure>", self.layout)

    def install(self, header):
        self.toggle = ttk.Button(header, command=self.switch)
        self.toggle.pack(side="right", padx=6)
        self.collect(self.body)
        for key, change in (("plus", 25), ("equal", 25), ("KP_Add", 25),
                            ("minus", -25), ("KP_Subtract", -25), ("0", 0)):
            self.root.bind(f"<Control-{key}>", lambda event, step=change: self.adjust(step))
        self.root.bind("<Control-Shift-plus>", lambda event: self.adjust(25))
        self.set_percent(self.tv)
        try:
            self.root.attributes("-zoomed", True)
        except tk.TclError:
            self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight() - 80}")

    def collect(self, parent):
        for widget in parent.winfo_children():
            options = {}
            if "font" in widget.keys():
                parts = widget.tk.splitlist(str(widget.cget("font")))
                if len(parts) >= 2 and parts[1].lstrip("-").isdigit():
                    options["font"] = parts
                elif not parts and isinstance(widget, (ttk.Entry, ttk.Combobox)):
                    options["font"] = ("sans", 11)
                elif parts in (("TkTextFont",), ("TkDefaultFont",)):
                    options["font"] = ("sans", 11)
            if "wraplength" in widget.keys() and widget.cget("wraplength"):
                options["wraplength"] = widget.winfo_pixels(widget.cget("wraplength"))
            if options:
                self.originals.append((widget, options))
            self.collect(widget)

    def switch(self):
        self.set_percent(100 if self.percent != 100 else self.tv)

    def adjust(self, step):
        self.set_percent(self.percent + step if step else self.tv)
        return "break"

    def set_percent(self, value):
        self.percent = max(100, min(400, value))
        scale = self.percent / 100

        def scaled(n):
            return round(int(n) * scale)

        self.dropdown_font.configure(size=scaled(11))
        self.style.configure(".", font=("sans", scaled(11)))
        self.style.configure("Treeview", rowheight=scaled(31))
        self.style.configure("TButton", padding=(scaled(12), scaled(8)))
        for widget, original in self.originals:
            if not widget.winfo_exists():
                continue
            options = {}
            if "font" in original:
                family, size, *attrs = original["font"]
                options["font"] = (family, scaled(size), *attrs)
            if "wraplength" in original:
                options["wraplength"] = scaled(original["wraplength"])
            widget.configure(**options)
        action = "TV mode" if self.percent == 100 else "Desktop"
        self.toggle.configure(text=f"{self.percent}% → {action}")
        self.root.after_idle(self.layout)

    def layout(self, event=None):
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        min_width = max(self.body.winfo_reqwidth(), 760 * self.percent // 100)
        min_height = max(self.body.winfo_reqheight(), 610 * self.percent // 100)
        for bar, needed, row, column in ((self.x, width < min_width, 1, 0),
                                         (self.y, height < min_height, 0, 1)):
            if needed:
                bar.grid(row=row, column=column, sticky="nsew")
            else:
                bar.grid_remove()
        w, h = max(width, min_width), max(height, min_height)
        self.canvas.itemconfigure(self.item, width=w, height=h)
        self.canvas.configure(scrollregion=(0, 0, w, h))
