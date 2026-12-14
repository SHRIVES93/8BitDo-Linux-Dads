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
