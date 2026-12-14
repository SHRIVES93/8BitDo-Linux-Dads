"""Shared controls and colors for the desktop app."""
import tkinter as tk
from tkinter import ttk

BG = "#101319"
PANEL = "#1e2430"
INK = "#f1f3f8"
MUTED = "#b6c1d2"
MINT = "#7be5c4"
CYAN = "#a6c5ff"
WARN = "#ffbc6c"


def scrollbar_layout(available, needed, thickness):
    """Solve both scrollbars together from the full allocation, not each other."""
    horizontal = vertical = False
    # Starting with neither bar, adding one can require the other. With two
    # axes the decisions settle in at most three passes for fixed content.
    for _ in range(3):
        width = max(1, available[0] - (thickness[1] if vertical else 0))
        height = max(1, available[1] - (thickness[0] if horizontal else 0))
        horizontal, vertical = needed[0] > width, needed[1] > height
    return (width, height), horizontal, vertical


class ScrollablePage(ttk.Frame):
    """Keep controls reachable in both directions, including keyboard focus."""

    def __init__(self, parent, padding=(12, 10), minimum=(0, 0)):
        super().__init__(parent)
        self.minimum = minimum
        self._layout_job = self._focus_job = None
        self._layout_shape = None
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, width=1, height=1)
        self.x = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.y = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.x.set, yscrollcommand=self.y.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.content = ttk.Frame(self.canvas, padding=padding)
        self.window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.bind("<Configure>", self.layout)
        self.canvas.bind("<Map>", lambda _: self.schedule_layout())
        self.content.bind("<Configure>", lambda _: self.schedule_layout())
        self.bind("<Destroy>", self._destroy, add="+")
        root = self.winfo_toplevel()
        root.bind("<Map>", self._mapped, add="+")
        root.bind("<FocusIn>", self._focus, add="+")
        root.bind("<Configure>", self._configured, add="+")
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            root.bind(event, self._wheel, add="+")

    def _destroy(self, event):
        if event.widget is self:
            for job in (self._layout_job, self._focus_job):
                if job:
                    self.after_cancel(job)

    def schedule_layout(self):
        if self._layout_job is None:
            self._layout_job = self.after_idle(self.layout)

    def _mapped(self, event):
        # Reopening an ancestor tab need not resize its existing canvas.
        # Resume deferred layout when this page or any ancestor is mapped.
        mapped = str(event.widget)
        if self.winfo_exists() and (mapped == str(self) or
                str(self).startswith(mapped.rstrip(".") + ".")):
            self.schedule_layout()

    def layout(self, _event=None):
        if self._layout_job:
            self.after_cancel(self._layout_job)
            self._layout_job = None
        actual_width, actual_height = self.canvas.winfo_width(), self.canvas.winfo_height()
        # Hidden notebook pages can have a 1px canvas while their wrapped
        # labels request alternating widths. Do not feed those requests back
        # into the canvas window until it has a visible, allocated viewport.
        if not self.canvas.winfo_viewable() or actual_width <= 1 or actual_height <= 1:
            return
        needed_width = max(self.minimum[0], self.content.winfo_reqwidth())
        needed_height = max(self.minimum[1], self.content.winfo_reqheight())
        (width, height), horizontal, vertical = scrollbar_layout(
            (self.winfo_width(), self.winfo_height()), (needed_width, needed_height),
            (self.x.winfo_reqheight(), self.y.winfo_reqwidth()))
        for bar, needed, row, column in ((self.x, horizontal, 1, 0), (self.y, vertical, 0, 1)):
            if needed:
                bar.grid(row=row, column=column, sticky="nsew")
            else:
                bar.grid_remove()
        size = max(width, needed_width), max(height, needed_height)
        self.canvas.itemconfigure(self.window, width=size[0], height=size[1])
        self.canvas.configure(scrollregion=(0, 0, *size))
        shape = (width, height, *size, actual_width, actual_height,
                 self.content.winfo_width(), self.content.winfo_height())
        if shape != self._layout_shape:
            self._layout_shape = shape
            # Zoom can move a button that already has focus, without emitting
            # another FocusIn. Reveal it after the new allocation settles.
            try:
                focused = self.focus_get()
            except (KeyError, tk.TclError):
                focused = None  # A Tcl-created dialog may own the focus.
            if focused is not None and self._contains(focused):
                self._schedule_reveal(focused)

    def _contains(self, widget):
        return str(widget) == str(self.content) or str(widget).startswith(str(self.content) + ".")

    def _focus(self, event):
        if self._contains(event.widget):
            self._schedule_reveal(event.widget)

    def _configured(self, event):
        # Pack/grid can move a focused child after its container is allocated.
        # Scrolling moves the container, not this child's local geometry, so
        # this does not force focus back into view after manual scrolling.
        if not self._contains(event.widget):
            return
        # Keep each canvas responsible for its own content. The outer page
        # follows late header/navigation requests; inner pages also need room
        # when wrapped text propagates a taller request after their layout.
        # Start at the parent so a nested viewport frame's own resize can
        # still update its owner, without feeding its descendants outward.
        ancestor = getattr(event.widget, "master", None)
        while ancestor is not None and not isinstance(ancestor, ScrollablePage):
            ancestor = getattr(ancestor, "master", None)
        if ancestor is self and (isinstance(self.master, (tk.Tk, tk.Toplevel)) or
                                 self.content.winfo_reqheight() > self.content.winfo_height()):
            self.schedule_layout()
        try:
            focused = self.focus_get()
        except (KeyError, tk.TclError):
            return
        if focused is event.widget:
            self._schedule_reveal(focused)

    def _schedule_reveal(self, widget):
        if self._focus_job:
            self.after_cancel(self._focus_job)
        self._focus_job = self.after_idle(lambda: self.reveal(widget))

    def reveal(self, widget, corrections=2):
        if self._focus_job:
            self.after_cancel(self._focus_job)
            self._focus_job = None
        if not widget.winfo_exists() or not widget.winfo_viewable() or not self.canvas.winfo_viewable():
            return
        region = tuple(map(float, self.tk.splitlist(self.canvas.cget("scrollregion"))))
        if len(region) != 4:
            return
        moved = False
        for index, axis in enumerate(("x", "y")):
            start = getattr(widget, "winfo_root" + axis)() - getattr(self.canvas, "winfo_root" + axis)()
            length = "width" if axis == "x" else "height"
            size = getattr(widget, "winfo_" + length)()
            viewport = getattr(self.canvas, "winfo_" + length)()
            if size > viewport - 16:
                change = start
            elif start < 8:
                change = start - 8
            elif start + size > viewport - 8:
                change = start + size - viewport + 8
            else:
                continue
            visible = getattr(self.canvas, "canvas" + axis)(0)
            extent = max(1, region[index + 2] - region[index])
            before = getattr(self.canvas, axis + "view")()
            getattr(self.canvas, axis + "view_moveto")((visible + change - region[index]) / extent)
            moved |= before != getattr(self.canvas, axis + "view")()
        # Canvas origins change before child window positions catch up. Bound
        # follow-up passes so nested viewports use settled screen coordinates.
        if moved and corrections:
            self._focus_job = self.after_idle(lambda: self.reveal(widget, corrections - 1))
            return
        # An inner viewport can move the focused widget after the outer one
        # handled FocusIn. Reveal it there again after the geometry settles.
        ancestor = self.master
        while ancestor is not None:
            if isinstance(ancestor, ScrollablePage):
                ancestor._schedule_reveal(widget)
                break
            ancestor = getattr(ancestor, "master", None)

    def _wheel(self, event):
        if not self._contains(event.widget) or event.widget.winfo_class() in (
                "Text", "Listbox", "Treeview", "Scrollbar", "TScrollbar", "TCombobox", "TSpinbox"):
            return
        axis = "x" if event.state & 1 else "y"
        direction = -1 if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0 else 1
        # Toplevel bindings run in registration order. Let the nearest page
        # that can move handle this event, even when an outer page bound first.
        # At its boundary, continue naturally in the containing viewport.
        ancestor = event.widget
        while ancestor is not None:
            if isinstance(ancestor, ScrollablePage):
                first, last = getattr(ancestor.canvas, axis + "view")()
                if (direction < 0 and first > 0) or (direction > 0 and last < 1):
                    if ancestor is self:
                        getattr(self.canvas, axis + "view_scroll")(direction * 3, "units")
                        return "break"
                    return
            ancestor = getattr(ancestor, "master", None)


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
    # A filled paragraph follows its container's width; its wrapped text must
    # not request that same width back through a nested canvas.
    label = ttk.Label(parent, text=text, foreground=color, width=1, anchor="w",
                      wraplength=690, justify="left")
    label.pack(fill="x", anchor="w", pady=(5, 8))

    def fit(_event=None):
        # Hidden notebook pages have no allocated viewport. Rewrapping their
        # requested size can alternate widths forever after a zoom change.
        # Fit after mapping, when the label has an actual visible allocation.
        if label.winfo_viewable() and label.winfo_width() > 1:
            width = max(160, label.winfo_width() - 4)
            if int(label.cget("wraplength")) != width:
                label.configure(wraplength=width)

    label.bind("<Configure>", fit)
    label.bind("<Map>", fit)


def table(parent, columns, height):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    tree = ttk.Treeview(frame, show="headings", selectmode="browse",
                        columns=[k for k, _, _ in columns], height=height)
    for key, label, width in columns:
        tree.heading(key, text=label)
        tree.column(key, width=width, minwidth=54)
    vertical = ttk.Scrollbar(frame, command=tree.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    return tree
