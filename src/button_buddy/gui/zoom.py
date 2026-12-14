"""Scale app-owned controls from their original sizes without rebuilding them."""
from math import gcd
import tkinter as tk
from tkinter import font, ttk

from .components import ScrollablePage


def tv_percent(height, pixels_per_point):
    # Account for desktops that already apply a high DPI scale.
    return max(125, min(300, 25 * round(height / (135 * pixels_per_point))))


def dropdown_rows(limit, count, row_height, extra, above, below):
    """Fit whole rows on the roomier side without expanding the caller's limit."""
    requested = max(1, min(limit, count) if limit > 0 else count)
    available = max(0, above, below)
    return min(requested, max(1, (available - extra) // max(1, row_height)))


# Pixel dimensions, never character widths or row counts. Resolve theme
# distances (which can use points on Tk 9) once, before applying zoom.
STYLE_DIMENSIONS = {
    "TButton": {"padding": (12, 8)},
    "TNotebook.Tab": {"padding": (12, 9)},
    "Treeview.Heading": {"padding": 5},
    "TEntry": {"padding": 5, "insertwidth": 1},
    "TCombobox": {"padding": 5, "arrowsize": "10.5p", "insertwidth": 1},
    "TSpinbox": {"padding": 5, "arrowsize": "7.5p", "insertwidth": 1},
    "TCheckbutton": {"padding": 2, "indicatorsize": "7.5p", "indicatormargin": (1, 1, 4, 1)},
    "TRadiobutton": {"padding": 2, "indicatorsize": "7.5p", "indicatormargin": (1, 1, 4, 1)},
    "TScrollbar": {"width": "10.5p", "arrowsize": "10.5p", "gripsize": "7.5p"},
}
WIDGET_DIMENSIONS = ("padding", "padx", "pady", "borderwidth", "highlightthickness",
                     "insertwidth", "selectborderwidth", "spacing1", "spacing2", "spacing3")


class DesktopZoom:
    def __init__(self, root, style):
        self.root, self.style = root, style
        self.tv = tv_percent(root.winfo_screenheight(), float(root.tk.call("tk", "scaling")))
        self.percent = 100
        self.originals = {}
        self.images = {}
        # Named Tk fonts cover classic widgets and Tk-owned message/file dialogs,
        # including widgets created later by Tcl rather than by Python.
        self.named_fonts = {}
        for name in font.names(root):
            if name.startswith("Tk"):
                # nametofont gained its root argument after Python 3.9. Bind
                # the existing font explicitly to this app's interpreter.
                named = font.Font(root=root, name=name, exists=True)
                self.named_fonts[name] = (named, named.cget("size"))
        self.metrics = {name: {key: self._pixels(value) for key, value in options.items()}
                        for name, options in STYLE_DIMENSIONS.items()}
        self.dialog_wrap = root.winfo_pixels("3i")
        # Tk caches each popup Listbox outside the Python widget tree.
        self.dropdown_font = font.Font(root=root, family="sans", size=11)
        root.option_add("*TCombobox*Listbox.font", str(self.dropdown_font))
        self.viewport = ScrollablePage(root, padding=(20, 10), minimum=(760, 610))
        self.viewport.pack(fill="both", expand=True)
        self.canvas, self.x, self.y = self.viewport.canvas, self.viewport.x, self.viewport.y
        self.body, self.item = self.viewport.content, self.viewport.window
        self.windows = {root: (self.viewport, (760, 610))}
        root.bind("<Map>", self._mapped, add="+")

    def _pixels(self, value):
        parts = value if isinstance(value, (tuple, list)) else self.root.tk.splitlist(str(value))
        return tuple(self.root.winfo_pixels(part) for part in parts)

    def install(self, header):
        self.toggle = ttk.Button(header, command=self.switch)
        self.toggle.pack(side="right", padx=6)
        # The interpreter-wide binding also works in the guide and Tk dialogs.
        # It cannot affect other applications or desktop authentication prompts.
        for key, change in (("plus", 25), ("equal", 25), ("KP_Add", 25),
                            ("minus", -25), ("KP_Subtract", -25), ("0", 0)):
            self.root.bind_all(f"<Control-{key}>", lambda event, step=change: self.adjust(step))
        self.root.bind_all("<Control-Shift-plus>", lambda event: self.adjust(25))
        self.collect(self.viewport)
        self.set_percent(self.tv)
        try:
            self.root.attributes("-zoomed", True)
        except tk.TclError:
            self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight() - 80}")

    def register_window(self, window, viewport, minimum):
        """Register a later-created app window at the current zoom immediately."""
        self.windows[window] = (viewport, minimum)
        window.bind("<Map>", self._mapped, add="+")
        self.collect(viewport)
        viewport.minimum = tuple(self.scaled(value) for value in minimum)
        viewport.schedule_layout()

    def register_images(self, images):
        """Keep stable PhotoImage names so changing a mascot pose remains safe."""
        for image in images:
            if image not in self.images:
                self.images[image] = image.copy()
        self._scale_images()

    def _scale_images(self):
        divisor = gcd(self.percent, 100)
        numerator, denominator = self.percent // divisor, 100 // divisor
        for image, original in self.images.items():
            # Zoom before subsampling so fractional factors do not round the
            # source down first. Keep the source for exact restoration.
            scaled = original.zoom(numerator).subsample(denominator)
            image.tk.call(str(image), "copy", str(scaled), "-shrink")

    def _mapped(self, event):
        # Tcl-created dialog widgets have no Python wrapper. Their fonts and
        # styles already follow the shared settings above.
        if isinstance(event.widget, tk.Misc):
            self.collect(event.widget)
            # Remapping a hidden panel can supply its original pack padding
            # again. Reapply cached values, never capture the scaled result.
            self._apply(event.widget, self.originals[event.widget])

    def _font(self, value):
        if not value or str(value) in self.named_fonts:
            return None
        parts = self.root.tk.splitlist(value)
        if len(parts) >= 2 and str(parts[1]).lstrip("-").isdigit():
            # Preserve negative sizes: Tk treats them as pixels, not points.
            return parts
        actual = font.Font(root=self.root, font=value).actual()
        attributes = [actual["weight"], actual["slant"]]
        attributes.extend(key for key in ("underline", "overstrike") if actual[key])
        return (actual["family"], actual["size"], *attributes)

    def collect(self, parent):
        """Idempotently register base values, including newly added text tags."""
        for widget in (parent, *parent.winfo_children()):
            fresh = widget not in self.originals
            if fresh:
                record = {"options": {}, "tags": {}, "columns": {}, "geometry": None}
                self.originals[widget] = record
                keys = widget.keys()
                if isinstance(widget, ttk.Combobox):
                    # Keep the caller's script first, including its values or
                    # height updates and Tcl error behavior. Register only once.
                    before = widget.cget("postcommand")
                    fit = widget.register(lambda control=widget: self._fit_dropdown(control))
                    widget.configure(postcommand=widget.tk.call("format", "%s\n%s", before, fit))
                if "font" in keys:
                    raw = widget.cget("font")
                    if isinstance(widget, (ttk.Entry, ttk.Combobox, ttk.Spinbox)) and (
                            not raw or str(raw) in ("TkTextFont", "TkDefaultFont")):
                        raw = ("sans", 11)
                    if parsed := self._font(raw):
                        record["options"]["font"] = parsed
                for key in (*WIDGET_DIMENSIONS, "wraplength"):
                    if key in keys:
                        pixels = self._pixels(widget.cget(key))
                        # Empty ttk options inherit their style. Preserve that
                        # inheritance instead of parsing/reapplying an empty
                        # distance; keep explicit zero dimensions unchanged.
                        if pixels and (key != "wraplength" or any(pixels)):
                            record["options"][key] = pixels
                # ttk.Scrollbar inherits tk.Scrollbar in Python, but exposes
                # its width through the style rather than a widget option.
                if isinstance(widget, tk.Scrollbar) and "width" in keys:
                    if pixels := self._pixels(widget.cget("width")):
                        record["options"]["width"] = pixels
                if isinstance(widget, (tk.Frame, ttk.Frame, tk.Canvas)):
                    for key in ("width", "height"):
                        if key in keys and (pixels := self._pixels(widget.cget(key))):
                            record["options"][key] = pixels
            record = self.originals[widget]
            if record["geometry"] is None and widget.winfo_manager() in ("pack", "grid"):
                manager = widget.winfo_manager()
                values = getattr(widget, manager + "_info")()
                record["geometry"] = (manager, {key: self._pixels(values[key])
                    for key in ("padx", "pady", "ipadx", "ipady") if key in values})
                fresh = True
            if isinstance(widget, tk.Text):
                for tag in widget.tag_names():
                    if tag in record["tags"]:
                        continue
                    options = {}
                    if parsed := self._font(widget.tag_cget(tag, "font")):
                        options["font"] = parsed
                    for key in ("spacing1", "spacing2", "spacing3", "lmargin1", "lmargin2", "rmargin"):
                        value = widget.tag_cget(tag, key)
                        if pixels := self._pixels(value):
                            options[key] = pixels
                    record["tags"][tag] = options
                    fresh = True
            if isinstance(widget, ttk.Treeview):
                for column in widget["columns"]:
                    if column not in record["columns"]:
                        record["columns"][column] = {key: widget.column(column, key)
                                                     for key in ("width", "minwidth")}
                        fresh = True
            if fresh:
                self._apply(widget, record)
            # Visit descendants without rebuilding widgets or form data.
            if widget is not parent:
                self.collect(widget)

    def scaled(self, value):
        return round(int(value) * self.percent / 100)

    def _options(self, original):
        result = {}
        for key, value in original.items():
            if key == "font":
                family, size, *attributes = value
                result[key] = (family, self.scaled(size), *attributes)
            else:
                values = tuple(self.scaled(part) for part in value)
                result[key] = values[0] if len(values) == 1 else values
        return result

    def _apply(self, widget, record):
        widget.configure(**self._options(record["options"]))
        if record["geometry"]:
            manager, options = record["geometry"]
            # Do not repack hidden wizard steps or display-mode panels.
            if widget.winfo_manager() == manager:
                getattr(widget, manager + "_configure")(**self._options(options))
        for tag, original in record["tags"].items():
            widget.tag_configure(tag, **self._options(original))
        if record["columns"]:
            self.fit_columns(widget, reset_widths=True)
        if "wraplength" in record["options"]:
            # Width-dependent text may need to refit even if its allocation
            # did not change after restoring the cached zoom dimensions.
            widget.event_generate("<<AppZoomApplied>>", when="tail")

    def fit_columns(self, widget, reset_widths=False):
        """Protect identities/status after zoom or a later inventory refresh."""
        heading = font.Font(root=self.root, font=self.style.lookup("Treeview.Heading", "font"))
        body = font.Font(root=self.root, font=self.style.lookup("Treeview", "font"))
        rows = widget.get_children()
        for column, original in self.originals[widget]["columns"].items():
            # Keep arbitrary device names bounded and manually widenable. All
            # other columns contain identities, connection types or status.
            content = 0
            if column != "name":
                content = max((body.measure(widget.set(row, column)) for row in rows), default=0)
            minimum = max(self.scaled(original["width"]), self.scaled(original["minwidth"]),
                          heading.measure(widget.heading(column, "text")) + self.scaled(18),
                          content + self.scaled(18))
            # Treeview may shrink stretched columns down to minwidth. Protect
            # their baseline and measured cells, not only the heading text.
            width = minimum if reset_widths else max(widget.column(column, "width"), minimum)
            widget.column(column, minwidth=minimum, width=width)

    def _fit_dropdown(self, widget):
        """Older Tk moves an oversized list above the field without fitting it."""
        popup = str(widget.tk.call("ttk::combobox::PopdownWindow", widget))
        rows = popup + ".f.l"
        if not widget.tk.getboolean(widget.tk.call("winfo", "exists", rows)):
            return  # Native menu popups, such as Aqua, manage their own bounds.
        record = self.originals[widget]
        if "dropdown_configure" not in record:
            record["dropdown_configure"] = widget.register(lambda: widget.tk.call(rows, "see", "active"))
        reveal = record["dropdown_configure"]
        if reveal not in str(widget.tk.call("bind", rows, "<Configure>")):
            # Tk selects the current item before resizing the list. Reveal it
            # again after real geometry settles, including a cached popup.
            widget.tk.call("bind", rows, "<Configure>", "+" + reveal)
        # Use the cached list and current font, including a caller's postcommand
        # changes. Let Tk measure frame/scrollbar chrome before limiting rows.
        widget.tk.call("ttk::combobox::ConfigureListbox", widget)
        self.root.update_idletasks()
        limit = int(widget.cget("height"))
        count = len(widget.tk.splitlist(widget.cget("values")))
        requested = max(1, min(limit, count) if limit > 0 else count)
        rendered = widget.tk.call(rows, "cget", "-font")
        line = int(widget.tk.call("font", "metrics", rendered, "-linespace"))
        # Tk listboxes add one inter-row pixel and both selection borders.
        line += 1 + 2 * widget.winfo_pixels(widget.tk.call(rows, "cget", "-selectborderwidth"))
        extra = max(0, int(widget.tk.call("winfo", "reqheight", popup)) - requested * line)
        style = widget.cget("style") or "TCombobox"
        offset = self._pixels(self.style.lookup(style, "postoffset", default=(0, 0, 0, 0)))
        _, dy, _, dh = (*offset, 0, 0, 0, 0)[:4]
        above = widget.winfo_rooty() + dy
        below = widget.winfo_screenheight() - above - widget.winfo_height() - dh
        visible = dropdown_rows(limit, count, line, extra, above, below)
        if visible == limit:
            return
        widget.configure(height=visible)

        def restore():
            if widget.winfo_exists() and int(widget.cget("height")) == visible:
                widget.configure(height=limit)

        # Post consumes -height in ConfigureListbox before update idletasks.
        # Restore the configured ceiling there, leaving the visible list capped.
        # Future opens and zoom changes can therefore expand back to that ceiling.
        self.root.after_idle(restore)

    def switch(self):
        self.set_percent(100 if self.percent != 100 else self.tv)

    def adjust(self, step):
        self.set_percent(self.percent + step if step else self.tv)
        return "break"

    def _dialog_lengths(self):
        # Tk's confirmation labels otherwise keep their original three-inch
        # width while their fonts grow, pushing the answer buttons off-screen.
        width = min(self.scaled(self.dialog_wrap),
                    self.root.winfo_screenwidth() - self.scaled(32))
        for name in ("msg", "dtl"):
            self.root.option_add(f"*Dialog.{name}.wrapLength", width)
        # A dialog can be open while Ctrl +/- changes zoom. Its Tcl-created
        # widgets have no Python wrapper, so update their existing options too.
        for parent in self.windows:
            for child in self.root.tk.call("winfo", "children", str(parent)):
                if self.root.tk.call("winfo", "class", child) != "Dialog":
                    continue
                for name in ("msg", "dtl"):
                    label = child + "." + name
                    if self.root.tk.call("winfo", "exists", label):
                        self.root.tk.call(label, "configure", "-wraplength", width)
                self.root.tk.call("tk::PlaceWindow", child, "widget", str(parent))

    def set_percent(self, value):
        for window, (viewport, _) in list(self.windows.items()):
            if window.winfo_exists():
                self.collect(viewport)
            else:
                del self.windows[window]
        self.percent = max(100, min(400, value))
        for named, size in self.named_fonts.values():
            named.configure(size=self.scaled(size))
        self.dropdown_font.configure(size=self.scaled(11))
        self.style.configure(".", font=("sans", self.scaled(11)))
        body_font = ("sans", self.scaled(11))
        line_height = font.Font(root=self.root, font=body_font).metrics("linespace")
        self.style.configure("Treeview", font=body_font,
                             rowheight=max(self.scaled(31), line_height + self.scaled(8)))
        # Clam's Heading font overrides '.', so it needs an explicit font too.
        self.style.configure("Treeview.Heading", font=("sans", self.scaled(11), "bold"))
        for name, original in self.metrics.items():
            self.style.configure(name, **self._options(original))
        # Keep even the longest action readable inside the smallest supported
        # window at 400%. Text grows; the label wraps instead of widening forever.
        self.style.configure("TButton", wraplength=360)
        # The theme's selected-tab padding otherwise overrides the scaled value.
        self.style.map("TNotebook.Tab", padding=[])
        for widget, original in list(self.originals.items()):
            if widget.winfo_exists():
                self._apply(widget, original)
            else:
                del self.originals[widget]
        self._scale_images()
        self._dialog_lengths()
        for viewport, minimum in self.windows.values():
            viewport.minimum = tuple(self.scaled(size) for size in minimum)
            viewport.schedule_layout()
        action = "TV mode" if self.percent == 100 else "Desktop"
        self.toggle.configure(text=f"{self.percent}% → {action}")

    def layout(self, event=None):
        self.viewport.layout(event)
