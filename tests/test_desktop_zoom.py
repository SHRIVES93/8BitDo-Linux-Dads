import unittest

from src.button_buddy.gui.zoom import DesktopZoom, dropdown_rows, tv_percent


class DesktopZoomTests(unittest.TestCase):
    def test_tv_size_accounts_for_dpi(self):
        self.assertEqual(tv_percent(1080, 4/3), 150)
        self.assertEqual(tv_percent(2160, 4/3), 300)
        self.assertEqual(tv_percent(2160, 8/3), 150)
        self.assertEqual(tv_percent(720, 4/3), 125)

    def test_dropdown_uses_whole_rows_on_the_roomier_side(self):
        for args, expected in (
                ((10, 12, 74, 8, 302, 666), 8),
                ((10, 12, 74, 8, 850, 118), 10),
                ((10, 12, 20, 8, 302, 738), 10),
                ((4, 12, 20, 8, 302, 738), 4),
                ((10, 2, 74, 8, 302, 666), 2),
                ((0, 12, 74, 8, 302, 666), 8),
                ((10, 0, 74, 8, 302, 666), 1),
                ((10, 12, 74, 8, 40, 60), 1)):
            with self.subTest(geometry=args):
                self.assertEqual(dropdown_rows(*args), expected)

    def test_scrollbars_are_solved_together_from_full_allocation(self):
        from src.button_buddy.gui.components import scrollbar_layout

        for content, expected in (
                ((760, 610), ((760, 610), False, False)),
                ((761, 580), ((760, 595), True, False)),
                ((740, 611), ((745, 610), False, True)),
                ((761, 600), ((745, 595), True, True)),
                ((750, 611), ((745, 595), True, True))):
            with self.subTest(content=content):
                self.assertEqual(scrollbar_layout((760, 610), content, (15, 15)), expected)

    @staticmethod
    def registration_fixture(widget_class, options):
        import tkinter as tk
        from types import SimpleNamespace
        from unittest.mock import Mock

        # A Tcl interpreter can parse the exact option representations without
        # an X display. cget rejects unknown options like a real Tk widget.
        zoom = object.__new__(DesktopZoom)
        zoom.root = SimpleNamespace(tk=tk.Tcl().tk, winfo_pixels=lambda value: int(value))
        zoom.percent, zoom.originals = 200, {}
        widget = Mock(spec=widget_class)
        widget.keys.return_value = tuple(options)
        widget.cget.side_effect = options.__getitem__
        widget.winfo_children.return_value = ()
        widget.winfo_manager.return_value = ""
        return zoom, widget

    def test_blank_inherited_distances_are_ignored_and_explicit_values_scale(self):
        from tkinter import ttk

        for value, expected in (("", None), ((), None), ("0", None), (96, 192)):
            with self.subTest(wraplength=value):
                zoom, widget = self.registration_fixture(ttk.Label,
                    {"wraplength": value, "padding": "", "borderwidth": 0})
                zoom.collect(widget)
                options = {"borderwidth": 0}
                if expected is not None:
                    options["wraplength"] = expected
                widget.configure.assert_called_once_with(**options)

    def test_only_classic_scrollbar_reads_its_widget_width(self):
        import tkinter as tk
        from tkinter import ttk

        for widget_class, options, expected in ((ttk.Scrollbar, {}, {}),
                                                (tk.Scrollbar, {"width": 14}, {"width": 28})):
            with self.subTest(widget_class=widget_class):
                zoom, widget = self.registration_fixture(widget_class, options)
                zoom.collect(widget)
                widget.configure.assert_called_once_with(**expected)

    def test_viewport_layout_defers_hidden_and_initial_one_pixel_canvases(self):
        from unittest.mock import Mock
        from src.button_buddy.gui.components import ScrollablePage

        for visible, width, height in ((False, 900, 600), (True, 1, 600), (True, 900, 1)):
            with self.subTest(visible=visible, size=(width, height)):
                viewport = Mock(spec=ScrollablePage)
                viewport._layout_job = "queued-layout"
                viewport.canvas = Mock()
                viewport.content = Mock()
                viewport.canvas.winfo_viewable.return_value = visible
                viewport.canvas.winfo_width.return_value = width
                viewport.canvas.winfo_height.return_value = height
                ScrollablePage.layout(viewport)
                viewport.after_cancel.assert_called_once_with("queued-layout")
                self.assertIsNone(viewport._layout_job)
                viewport.content.winfo_reqwidth.assert_not_called()
                viewport.content.winfo_reqheight.assert_not_called()
                viewport.canvas.itemconfigure.assert_not_called()

    def test_reveal_uses_canvas_bounds_and_scrollregion_extent(self):
        import tkinter as tk
        from unittest.mock import Mock
        from src.button_buddy.gui.components import ScrollablePage

        viewport = object.__new__(ScrollablePage)
        viewport.tk = tk.Tcl().tk
        viewport._focus_job = None
        viewport.master = None
        viewport.canvas = canvas = Mock()
        canvas.winfo_viewable.return_value = True
        canvas.cget.return_value = "0 0 1000 500"
        canvas.winfo_rootx.return_value = 10
        canvas.winfo_rooty.return_value = 20
        canvas.winfo_width.return_value = canvas.winfo_height.return_value = 100
        canvas.canvasx.return_value = canvas.canvasy.return_value = 0
        canvas.xview.side_effect = ((0, .1), (.188, .288))
        canvas.yview.side_effect = ((0, .2), (.756, .956))
        target = Mock()
        target.winfo_exists.return_value = target.winfo_viewable.return_value = True
        target.winfo_rootx.return_value = 250
        target.winfo_rooty.return_value = 450
        target.winfo_width.return_value = target.winfo_height.return_value = 40
        viewport.reveal(target, corrections=0)
        canvas.xview_moveto.assert_called_once_with(.188)
        canvas.yview_moveto.assert_called_once_with(.756)

    def test_zoom_preserves_entry_and_restores_font(self):
        import tkinter as tk
        from tkinter import ttk
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        zoom = DesktopZoom(root, ttk.Style(root))
        entry = ttk.Entry(zoom.body, font=("sans", 12))
        entry.pack()
        entry.insert(0, "unsaved")
        zoom.install(zoom.body)
        root.update()
        root.focus_force()
        root.update()
        root.event_generate("<Control-Shift-plus>")
        root.update()
        self.assertEqual(zoom.percent, zoom.tv + 25)
        self.assertTrue(zoom.canvas.xview())
        zoom.adjust(0)
        self.assertEqual(zoom.percent, zoom.tv)
        zoom.switch()
        self.assertEqual(int(root.tk.splitlist(str(entry.cget("font")))[1]), 12)
        self.assertEqual(entry.get(), "unsaved")

    def test_receiver_popup_tracks_zoom_after_first_open(self):
        import tkinter as tk
        from tkinter import font, ttk
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        zoom = DesktopZoom(root, ttk.Style(root))
        picker = ttk.Combobox(zoom.body, state="readonly", width=28,
                              values=("2dc8:2031 · 1-11.2", "2dc8:2031 · 1-11.3"))
        picker.pack()
        picker.current(1)
        zoom.install(zoom.body)
        root.update()
        heights = []
        for percent in (100, 200, 300, 100):
            zoom.set_percent(percent)
            root.update()
            root.tk.call("ttk::combobox::Post", picker)
            root.update()
            popup = root.tk.call("ttk::combobox::PopdownWindow", picker)
            rows = f"{popup}.f.l"
            try:
                row_font = root.tk.call(rows, "cget", "-font")
                self.assertEqual(font.Font(root=root, font=row_font).actual("size"),
                                 font.Font(root=root, font=picker.cget("font")).actual("size"))
                heights.append(root.tk.call(rows, "bbox", 0)[3])
            finally:
                root.tk.call("ttk::combobox::Unpost", picker)
            self.assertEqual(picker.current(), 1)
        self.assertLess(heights[0], heights[1])
        self.assertLess(heights[1], heights[2])
        self.assertEqual(heights[0], heights[3])

    def test_long_popup_fits_and_keeps_current_and_scrolled_choices_reachable(self):
        import faulthandler
        import tkinter as tk
        from tkinter import font, ttk

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        faulthandler.dump_traceback_later(30, exit=True)
        self.addCleanup(faulthandler.cancel_dump_traceback_later)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Review.TCombobox", postoffset=(0, 5, 0, 9))
        zoom = DesktopZoom(root, style)
        values = tuple("Shortcut " + chr(index) for index in range(ord("O"), ord("Z") + 1))
        picker = ttk.Combobox(root, state="readonly", style="Review.TCombobox", width=14,
                              height=10, values=values[:4])
        calls, selections = [], []

        def before_post(marker):
            calls.append((marker, int(picker.cget("height"))))
            picker.configure(values=values)

        picker.configure(postcommand=(picker.register(before_post), "existing callback"))
        picker.bind("<<ComboboxSelected>>", lambda _: selections.append(picker.current()))
        picker.place(x=25, y=100)
        zoom.collect(picker)
        zoom.install(zoom.body)
        root.attributes("-zoomed", False)
        root.geometry(f"{root.winfo_screenwidth() - 100}x{root.winfo_screenheight() - 100}+20+20")
        root.update()
        visible_counts = {}
        for percent in (100, 150, 200, 400, 100):
            zoom.set_percent(percent)
            root.update()
            for position in ("middle", "low"):
                y = root.winfo_height() // 2 if position == "middle" else (
                    root.winfo_height() - picker.winfo_reqheight() - 20)
                picker.place_configure(y=y)
                root.update()
                for current in (values.index("Shortcut R"), len(values) - 1):
                    with self.subTest(percent=percent, position=position, current=current):
                        picker.current(current)
                        root.tk.call("ttk::combobox::Post", picker)
                        root.update()
                        popup = str(root.tk.call("ttk::combobox::PopdownWindow", picker))
                        rows = popup + ".f.l"
                        try:
                            for axis, size in (("x", "width"), ("y", "height")):
                                start = int(root.tk.call("winfo", "root" + axis, popup))
                                end = start + int(root.tk.call("winfo", size, popup))
                                self.assertGreaterEqual(start, 0)
                                self.assertLessEqual(end, getattr(root, "winfo_screen" + size)())
                            rendered = root.tk.call(rows, "cget", "-font")
                            self.assertEqual(font.Font(root=root, font=rendered).actual("size"),
                                             font.Font(root=root, font=picker.cget("font")).actual("size"))
                            self.assertEqual(int(picker.cget("height")), 10)
                            count = int(root.tk.call(rows, "cget", "-height"))
                            self.assertLessEqual(count, 10)
                            if percent == 100:
                                self.assertEqual(count, 10)
                            visible_counts[percent, position] = count
                            self.assertEqual(int(root.tk.call(rows, "size")), len(values))
                            self.assertEqual(tuple(map(int, root.tk.splitlist(root.tk.call(rows, "curselection")))),
                                             (current,))
                            # A cached ten-row list shrinking at 400% must still
                            # reveal the selected final item, before any scroll.
                            for step, index in enumerate((current, *range(len(values)))):
                                if step:
                                    root.tk.call(rows, "see", index)
                                    root.update_idletasks()
                                bounds = root.tk.call(rows, "bbox", index)
                                self.assertTrue(bounds, f"row {index} is unreachable")
                                _, top, _, height = bounds
                                self.assertGreaterEqual(top, 0)
                                self.assertLessEqual(top + height, int(root.tk.call("winfo", "height", rows)))
                        finally:
                            root.tk.call("ttk::combobox::Unpost", picker)
                        self.assertEqual(picker.current(), current)
                        self.assertEqual(tuple(picker.cget("values")), values)
        self.assertEqual(calls, [("existing callback", 10)] * 20)
        self.assertEqual(selections, [])
        self.assertEqual(visible_counts[100, "middle"], 10)
        self.assertLessEqual(visible_counts[400, "middle"], visible_counts[100, "middle"])


class FullWidgetScalingTests(unittest.TestCase):
    def checkpoint(self, phase):
        import sys

        print(f"\n[full Tk scaling] {self._testMethodName}: {phase}", file=sys.stderr, flush=True)

    def setUp(self):
        import faulthandler
        import os
        from pathlib import Path
        import tempfile
        import tkinter as tk
        from unittest.mock import patch
        from src.button_buddy import config, gui

        if not os.environ.get("DISPLAY"):
            self.skipTest("needs an X display")
        # Tcl's update can keep processing geometry callbacks indefinitely.
        # A Python timer on the Tk thread cannot interrupt that condition.
        faulthandler.dump_traceback_later(30, exit=True)
        self.addCleanup(faulthandler.cancel_dump_traceback_later)
        self.checkpoint("starting setup")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        settings = patch.object(config, "CONFIG", Path(self.tmp.name) / "config")
        settings.start()
        self.addCleanup(settings.stop)
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        update = self.root.update

        def trace_update():
            percent = getattr(getattr(self, "zoom", None), "percent", "building")
            self.checkpoint(f"update begin at {percent}%")
            result = update()
            self.checkpoint(f"update end at {percent}%")
            return result

        self.root.update = trace_update
        self.checkpoint("constructing App")
        self.app = gui.App(self.root, None)
        self.checkpoint("App constructed")
        self.zoom = self.app.zoom
        self.root.geometry("900x690")
        self.checkpoint("setting initial 100%")
        self.zoom.set_percent(100)
        self.checkpoint("initial 100% set")
        self.root.update()
        self.checkpoint("setup complete")

    def test_first_mapped_viewports_fill_their_available_allocation(self):
        self.root.geometry("1200x800")
        self.root.update()
        self.assertGreaterEqual(self.zoom.body.winfo_width(), self.zoom.canvas.winfo_width())
        self.assertGreaterEqual(self.zoom.body.winfo_height(), self.zoom.canvas.winfo_height())
        for name, page in self.app.pages.items():
            with self.subTest(page=name):
                self.app.open_settings(name)
                self.root.update()
                self.assertTrue(page.canvas.winfo_viewable())
                self.assertGreater(page.canvas.winfo_width(), 900)
                self.assertGreaterEqual(page.content.winfo_width(), page.canvas.winfo_width())
                self.assertGreaterEqual(page.content.winfo_height(), page.canvas.winfo_height())
                region = tuple(map(float, self.root.tk.splitlist(page.canvas.cget("scrollregion"))))
                self.assertEqual(region[2:], (page.content.winfo_width(), page.content.winfo_height()))

    def test_hidden_recovery_page_defers_layout_and_reopens_at_current_zoom(self):
        from tkinter import font

        page = self.app.pages["Recovery"]
        self.app.logs.configure(state="normal")
        self.app.logs.insert("end", "Keep this recovery log\n")
        self.app.logs.configure(state="disabled")
        self.app.values["RESUME_DELAY"].set("23")
        for percent in (200, 400, 100):
            with self.subTest(percent=percent):
                self.app.hub.select(self.app.home)
                self.root.update()
                self.assertFalse(page.canvas.winfo_viewable())
                before = tuple(page.canvas.itemcget(page.window, key) for key in ("width", "height"))
                self.zoom.set_percent(percent)
                self.root.update()
                self.assertEqual(tuple(page.canvas.itemcget(page.window, key) for key in ("width", "height")), before)
                self.assertIsNone(page._layout_job)
                self.app.open_settings("Recovery")
                self.root.update()
                self.assertTrue(page.canvas.winfo_viewable())
                self.assertGreater(page.canvas.winfo_width(), 1)
                self.assertGreater(page.canvas.winfo_height(), 1)
                self.assertGreaterEqual(page.content.winfo_width(), page.content.winfo_reqwidth())
                self.assertGreaterEqual(page.content.winfo_height(), page.content.winfo_reqheight())
                self.assertEqual(font.Font(root=self.root, font=self.app.logs.cget("font")).actual("size"),
                                 round(10 * percent / 100))
                self.assertEqual(self.app.logs.get("1.0", "end-1c"), "Keep this recovery log\n")
                self.assertEqual(self.app.values["RESUME_DELAY"].get(), "23")

    def test_every_table_heading_row_and_column_scales_without_losing_selection(self):
        from tkinter import font

        app = self.app
        # The guided connection table is now an explicit details disclosure.
        app.quick.toggle_details()
        tables = ((app.quick.device_table, None), (app.usb, "USB & receiver"), (app.bt, "Bluetooth"))
        original_heights = {tree: tree.cget("height") for tree, _ in tables}
        for tree, _ in tables:
            tree.unbind("<<TreeviewSelect>>")
            tree.insert("", "end", iid="scale-probe", values=("Example",) * len(tree["columns"]))
            tree.selection_set("scale-probe")
        baseline = {}
        for percent in (100, self.zoom.tv, 200, 400, 100):
            self.checkpoint(f"tables: setting {percent}%")
            self.zoom.set_percent(percent)
            for tree, page in tables:
                with self.subTest(percent=percent, page=page):
                    if page:
                        app.open_settings(page)
                    else:
                        app.hub.select(app.home)
                        app.quick.go(0, check=False)
                    self.root.update()
                    tree.see("scale-probe")
                    self.root.update()
                    bounds = tree.bbox("scale-probe")
                    self.assertTrue(bounds)
                    heading = font.Font(root=self.root, font=self.zoom.style.lookup("Treeview.Heading", "font"))
                    body = font.Font(root=self.root, font=self.zoom.style.lookup("Treeview", "font"))
                    self.assertEqual(heading.actual("size"), round(11 * percent / 100))
                    self.assertEqual(body.actual("size"), heading.actual("size"))
                    self.assertGreaterEqual(bounds[3], body.metrics("linespace"))
                    self.assertEqual(tree.cget("height"), original_heights[tree])
                    for column in tree["columns"]:
                        self.assertGreaterEqual(tree.column(column, "width"),
                                                heading.measure(tree.heading(column, "text")) + round(10 * percent / 100))
                    sizes = bounds[1], bounds[3]
                    if percent == 100:
                        if tree in baseline:
                            self.assertEqual(sizes, baseline[tree])
                        else:
                            baseline[tree] = sizes
                    else:
                        self.assertGreater(sizes[0], baseline[tree][0])
                        self.assertGreater(sizes[1], baseline[tree][1])
                    self.assertEqual(tree.selection(), ("scale-probe",))
                    self.assertTrue(tree.cget("xscrollcommand"))

    def test_late_inventory_keeps_identity_and_status_cells_complete_at_every_zoom(self):
        from tkinter import font
        from unittest.mock import patch
        from tests.test_usb_wake_gui import device

        usb = {**device("1-11.2.3.4.5.6", state="unsupported", saved_state="disabled"),
               "id": "dddd:dddd", "inputs": [], "drivers": ["hid-generic"], "xpad_candidate": False}
        bluetooth = {"name": "Fixture Bluetooth controller", "address": "DD:DD:DD:DD:DD:DD",
                     "adapter": "hci12", "paired": False, "connected": True, "trusted": False}
        app = self.app
        app.quick.toggle_details()
        tables = (
            (app.quick.device_table, None, app.quick.scan_devices, ([usb], [bluetooth], [])),
            (app.usb, "USB & receiver", app.scan_usb, ([usb], {"state": "missing"}, [])),
            (app.bt, "Bluetooth", lambda: app.scan_bt("list"), [bluetooth]),
        )
        for tree, _, _, _ in tables:
            tree.unbind("<<TreeviewSelect>>")
        self.root.geometry("760x610")
        baseline = {}
        for percent in (100, self.zoom.tv, 200, 400, 100):
            self.zoom.set_percent(percent)
            for tree, page, refresh, inventory in tables:
                with self.subTest(percent=percent, page=page):
                    if page:
                        app.open_settings(page)
                    else:
                        app.hub.select(app.home)
                        app.quick.go(0, check=False)
                    self.root.update()
                    # Populate after the tree is mapped at the requested zoom.
                    # No hardware/service work is run by this fixture callback.
                    with patch.object(app, "run", side_effect=lambda label, work, done: done(inventory)):
                        refresh()
                    self.root.update()
                    body = font.Font(root=self.root, font=self.zoom.style.lookup("Treeview", "font"))
                    minimums = {column: tree.column(column, "minwidth") for column in tree["columns"]}
                    for row in tree.get_children():
                        tree.see(row)
                        self.root.update()
                        for column in tree["columns"]:
                            self.assertGreaterEqual(minimums[column],
                                self.zoom.scaled(self.zoom.originals[tree]["columns"][column]["width"]))
                            if column != "name":
                                required = body.measure(tree.set(row, column)) + self.zoom.scaled(18)
                                self.assertGreaterEqual(minimums[column], required)
                                self.assertGreaterEqual(tree.bbox(row, column)[2], required)
                    selected = tree.get_children()[0]
                    tree.selection_set(selected)
                    # Re-fitting an unchanged inventory must not compound
                    # minimums or discard a manually widened name column.
                    tree.column("name", width=tree.column("name", "width") + 80)
                    widened = tree.column("name", "width")
                    for _ in range(2):
                        self.zoom.fit_columns(tree)
                    self.assertEqual(tree.column("name", "width"), widened)
                    self.assertEqual(tree.selection(), (selected,))
                    self.assertEqual(minimums, {column: tree.column(column, "minwidth") for column in tree["columns"]})
                    if percent == 100:
                        if tree in baseline:
                            self.assertEqual(minimums, baseline[tree])
                        else:
                            baseline[tree] = minimums

    def test_controls_indicators_scrollbars_and_images_have_scaled_geometry(self):
        import tkinter as tk
        from tkinter import ttk
        from tkinter.scrolledtext import ScrolledText

        pane = ttk.Frame(self.zoom.body)
        pane.pack()
        entry = ttk.Entry(pane, width=12)
        entry.pack()
        entry.insert(0, "keep this")
        spin = ttk.Spinbox(pane, width=4, from_=0, to=60)
        spin.pack()
        spin.set("23")
        remember = tk.StringVar(master=pane, value="1")
        check = ttk.Checkbutton(pane, text="Remember", variable=remember)
        check.pack()
        radio = ttk.Radiobutton(pane, text="Choice", value="one")
        radio.pack()
        report = ScrolledText(pane, width=20, height=3)
        report.pack()
        self.zoom.collect(pane)
        before = None
        for percent in (100, self.zoom.tv, 200, 400, 100):
            with self.subTest(percent=percent):
                self.checkpoint(f"controls: setting {percent}%")
                self.zoom.set_percent(percent)
                self.root.update()
                def indicator_width(widget):
                    y = widget.winfo_height() // 2
                    return sum("indicator" in widget.identify(x, y)
                               for x in range(widget.winfo_width()))
                sizes = (entry.winfo_reqheight(), spin.winfo_reqheight(),
                         indicator_width(check), indicator_width(radio),
                         self.zoom.y.winfo_reqwidth(), report.vbar.winfo_reqwidth(),
                         self.app.poses["family"].width())
                if percent == 100:
                    if before:
                        self.assertEqual(sizes, before)
                    else:
                        before = sizes
                        self.assertTrue(all(value > 0 for value in before))
                else:
                    for actual, original in zip(sizes, before):
                        self.assertGreater(actual, original)
                self.assertEqual(entry.get(), "keep this")
                self.assertEqual(spin.get(), "23")
                self.assertEqual(remember.get(), "1")
                self.assertEqual((entry.cget("width"), spin.cget("width")), (12, 4))
                self.assertEqual((report.cget("width"), report.cget("height")), (20, 3))

    def test_later_widgets_and_repeated_registration_do_not_compound_scaling(self):
        from tkinter import font, ttk
        from tkinter.scrolledtext import ScrolledText

        self.zoom.set_percent(200)
        pane = ttk.Frame(self.zoom.body, padding=9)
        pane.pack(pady=8)
        title = ttk.Label(pane, text="A later widget", font=("sans", -16, "bold"))
        title.pack(padx=7)
        report = ScrolledText(pane, width=20, height=3, font=("sans", 11))
        report.tag_configure("step", font=("sans", 12, "bold"), spacing1=8)
        report.insert("end", "A tagged heading", "step")
        report.pack()
        self.root.update()
        # Mapping at an existing zoom registers new app-owned controls.
        self.assertEqual(int(self.root.tk.splitlist(title.cget("font"))[1]), -32)
        for _ in range(3):
            self.zoom.collect(pane)
            self.zoom.set_percent(200)
        self.assertEqual(int(self.root.tk.splitlist(title.cget("font"))[1]), -32)
        self.assertEqual(font.Font(root=self.root, font=report.tag_cget("step", "font")).actual("size"), 24)
        self.assertEqual(int(report.tag_cget("step", "spacing1")), 16)
        self.assertEqual(tuple(map(int, self.root.tk.splitlist(pane.cget("padding")))), (18,))
        pane.pack_forget()
        self.root.update()
        pane.pack(pady=8)
        self.root.update()
        # Reopening a panel with its base padding must keep the current scale.
        self.assertEqual(int(pane.pack_info()["pady"]), 16)
        report.tag_configure("later", font=("sans", 10, "italic"))
        self.zoom.collect(pane)
        self.assertEqual(font.Font(root=self.root, font=report.tag_cget("later", "font")).actual("size"), 20)
        self.zoom.set_percent(100)
        self.assertEqual(int(self.root.tk.splitlist(title.cget("font"))[1]), -16)
        self.assertEqual(font.Font(root=self.root, font=report.tag_cget("step", "font")).actual("size"), 12)
        self.assertEqual(int(report.tag_cget("step", "spacing1")), 8)
        pane.destroy()
        self.zoom.set_percent(400)
        self.root.update()

    def test_help_opened_later_tracks_zoom_tags_keys_and_reopens_at_current_size(self):
        from tkinter import font

        self.zoom.set_percent(200)
        self.app.show_guide()
        guide = self.app.user_guide
        self.root.update()
        guide.jump.focus_force()
        self.root.update()
        for percent in (200, 400, 100):
            with self.subTest(percent=percent):
                self.zoom.set_percent(percent)
                self.root.update()
                self.assertEqual(font.Font(root=self.root, font=guide.menu.cget("font")).actual("size"),
                                 round(12 * percent / 100))
                self.assertEqual(font.Font(root=self.root, font=guide.text.cget("font")).actual("size"),
                                 round(11 * percent / 100))
                self.assertEqual(font.Font(root=self.root, font=guide.text.tag_cget("step", "font")).actual("size"),
                                 round(11 * percent / 100))
                self.assertEqual(int(guide.text.tag_cget("step", "spacing1")), round(10 * percent / 100))
                self.assertIs(self.root.focus_get(), guide.jump)
                for axis, size in (("x", "width"), ("y", "height")):
                    start = getattr(guide.jump, "winfo_root" + axis)() - getattr(guide.viewport.canvas, "winfo_root" + axis)()
                    self.assertGreaterEqual(start, 0)
                    self.assertLessEqual(start + getattr(guide.jump, "winfo_" + size)(),
                                         getattr(guide.viewport.canvas, "winfo_" + size)())
        guide.menu.focus_force()
        self.root.update()
        guide.menu.event_generate("<Control-Shift-plus>")
        self.root.update()
        self.assertEqual(self.zoom.percent, 125)
        guide.window.destroy()
        self.zoom.set_percent(200)
        self.app.show_guide()
        self.root.update()
        self.assertEqual(font.Font(root=self.root, font=self.app.user_guide.text.cget("font")).actual("size"), 22)

    def test_focus_reveals_far_right_and_bottom_controls_in_nested_viewports(self):
        from tkinter import ttk
        from src.button_buddy.gui.components import ScrollablePage

        pane = ScrollablePage(self.zoom.body)
        pane.configure(width=400, height=240)
        pane.grid_propagate(False)
        pane.pack(fill="both", expand=True)
        ttk.Frame(pane.content, width=900, height=700).grid(row=0, column=0)
        target = ttk.Button(pane.content, text="Reach this")
        target.grid(row=1, column=1)
        self.zoom.collect(pane)
        self.zoom.set_percent(400)
        self.root.geometry("900x690")
        self.root.update()
        target.focus_force()
        self.root.update()
        self.root.update_idletasks()
        for viewport in (pane, self.zoom.viewport):
            for axis, size in (("x", "width"), ("y", "height")):
                start = getattr(target, "winfo_root" + axis)() - getattr(viewport.canvas, "winfo_root" + axis)()
                self.assertGreaterEqual(start, 0)
                self.assertLessEqual(start + getattr(target, "winfo_" + size)(),
                                     getattr(viewport.canvas, "winfo_" + size)())

    def test_mouse_wheel_uses_inner_viewport_then_bubbles_at_its_boundary(self):
        from tkinter import ttk
        from src.button_buddy.gui.components import ScrollablePage

        pane = ScrollablePage(self.zoom.body, minimum=(5000, 5000))
        pane.configure(height=260)
        pane.grid_propagate(False)
        pane.pack(fill="both", expand=True)
        target = ttk.Label(pane.content, text="Scroll here")
        target.pack()
        self.zoom.set_percent(200)
        self.root.update()
        for axis, state in (("y", 0), ("x", 1)):
            with self.subTest(axis=axis):
                move = axis + "view_moveto"
                read = axis + "view"
                getattr(pane.canvas, move)(0)
                getattr(self.zoom.canvas, move)(0)
                before = getattr(self.zoom.canvas, read)()
                target.event_generate("<Button-5>", state=state)
                self.root.update()
                self.assertGreater(getattr(pane.canvas, read)()[0], 0)
                self.assertEqual(getattr(self.zoom.canvas, read)(), before)
                getattr(pane.canvas, move)(1)
                target.event_generate("<Button-5>", state=state)
                self.root.update()
                self.assertGreater(getattr(self.zoom.canvas, read)()[0], before[0])

    def test_long_action_wraps_and_is_reachable_at_400_percent(self):
        from tkinter import font, ttk

        self.root.geometry("760x610")
        self.zoom.set_percent(400)
        target = ttk.Button(self.zoom.body, text="Use this adapter and enable wake",
                            style="Primary.TButton")
        target.pack()
        self.root.update()
        target.focus_force()
        self.root.update()
        rendered = font.Font(root=self.root, font=self.zoom.style.lookup("Primary.TButton", "font"))
        self.checkpoint(f"long action button={target.winfo_geometry()} "
                        f"requested={target.winfo_reqwidth()}x{target.winfo_reqheight()} "
                        f"font={rendered.actual()} viewport={self.zoom.canvas.winfo_geometry()} "
                        f"content={self.zoom.body.winfo_geometry()} "
                        f"region={self.zoom.canvas.cget('scrollregion')} "
                        f"views={self.zoom.canvas.xview()},{self.zoom.canvas.yview()} "
                        f"relative={target.winfo_rootx() - self.zoom.canvas.winfo_rootx()},"
                        f"{target.winfo_rooty() - self.zoom.canvas.winfo_rooty()}")
        self.assertGreater(target.winfo_reqheight(), 2 * rendered.metrics("linespace"))
        for axis, size in (("x", "width"), ("y", "height")):
            start = getattr(target, "winfo_root" + axis)() - getattr(self.zoom.canvas, "winfo_root" + axis)()
            self.assertGreaterEqual(start, 0)
            self.assertLessEqual(start + getattr(target, "winfo_" + size)(),
                                 getattr(self.zoom.canvas, "winfo_" + size)())

    def test_tk_confirmation_fonts_and_buttons_scale_without_changing_the_answer(self):
        from tkinter import font, messagebox

        readings = []
        for percent in (100, 200, 400):
            self.zoom.set_percent(percent)
            errors = []
            def inspect_and_close():
                dialog = ".__tk__messagebox"
                try:
                    if percent == 100:
                        self.zoom.set_percent(200)
                        self.root.update()
                        self.assertEqual(int(self.root.tk.call(dialog + ".msg", "cget", "-wraplength")),
                                         min(self.zoom.scaled(self.zoom.dialog_wrap),
                                             self.root.winfo_screenwidth() - self.zoom.scaled(32)))
                        self.zoom.set_percent(100)
                    # Tk may enter the modal wait before its message/button
                    # frames have processed their final Map/Configure events.
                    self.root.update()
                    rendered = font.Font(root=self.root, font=self.root.tk.call(dialog + ".msg", "cget", "-font"))
                    readings.append((rendered.actual("size"), self.root.tk.call("winfo", "reqheight", dialog + ".no")))
                    geometry = {path: tuple(self.root.tk.call("winfo", key, path)
                                           for key in ("rootx", "rooty", "width", "height", "reqwidth", "reqheight"))
                                for path in (dialog, dialog + ".msg", dialog + ".no")}
                    self.checkpoint(f"dialog {percent}% screen={self.root.winfo_screenwidth()}x"
                                    f"{self.root.winfo_screenheight()} font={rendered.actual()} "
                                    f"wrap={self.root.tk.call(dialog + '.msg', 'cget', '-wraplength')} "
                                    f"geometry(rootx,rooty,width,height,reqwidth,reqheight)={geometry}")
                    for axis, size in (("x", "width"), ("y", "height")):
                        start = int(self.root.tk.call("winfo", "root" + axis, dialog + ".no"))
                        end = start + int(self.root.tk.call("winfo", size, dialog + ".no"))
                        self.assertGreaterEqual(start, 0, f"{percent}% dialog {axis} start")
                        self.assertLessEqual(end, getattr(self.root, "winfo_screen" + size)(),
                                             f"{percent}% dialog {axis} end")
                except Exception as exc:
                    import traceback
                    traceback.print_exc()
                    errors.append(exc)
                finally:
                    self.root.tk.call("destroy", dialog)
            self.root.after(100, inspect_and_close)
            self.assertFalse(messagebox.askyesno("Scaling check",
                "Refresh the TV automatically when the gamepad input reappears, without pressing Xbox/Guide/Home? "
                "This replaces the current watcher and starts at login. All screens turn off for two seconds. "
                "HDMI audio may briefly cut out. The PC must already be awake.", parent=self.root, default="no"))
            if errors:
                raise errors[0]
        for smaller, larger in zip(readings, readings[1:]):
            self.assertGreater(larger[0], smaller[0])
            self.assertGreater(larger[1], smaller[1])
