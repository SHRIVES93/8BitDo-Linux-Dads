import unittest

from src.button_buddy.gui.zoom import DesktopZoom, tv_percent


class DesktopZoomTests(unittest.TestCase):
    def test_tv_size_accounts_for_dpi(self):
        self.assertEqual(tv_percent(1080, 4/3), 150)
        self.assertEqual(tv_percent(2160, 4/3), 300)
        self.assertEqual(tv_percent(2160, 8/3), 150)
        self.assertEqual(tv_percent(720, 4/3), 125)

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
