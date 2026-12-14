"""Primary settings and prerequisite actions must remain reachable at small sizes."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class LayoutTests(unittest.TestCase):
    def checkpoint(self, phase):
        print(f"\n[layout] {self._testMethodName}: {phase}", file=sys.stderr, flush=True)

    def setUp(self):
        from collections import defaultdict, deque
        import faulthandler
        from src.button_buddy import config, gui
        from src.button_buddy.gui.components import ScrollablePage

        faulthandler.dump_traceback_later(30, exit=True)
        self.addCleanup(faulthandler.cancel_dump_traceback_later)
        self.checkpoint("starting setup")
        calls = defaultdict(int)
        recent = defaultdict(lambda: deque(maxlen=8))
        layout, reveal = ScrollablePage.layout, ScrollablePage.reveal

        def trace_layout(viewport, event=None):
            key = "layout", viewport
            calls[key] += 1
            recent[key].append((viewport.canvas.winfo_width(), viewport.canvas.winfo_height(),
                viewport.content.winfo_reqwidth(), viewport.content.winfo_reqheight(),
                viewport.content.winfo_width(), viewport.content.winfo_height(),
                viewport.canvas.winfo_viewable(), viewport.x.winfo_ismapped(), viewport.y.winfo_ismapped()))
            if calls[key] in (100, 1000) or calls[key] % 10000 == 0:
                self.checkpoint(f"layout {viewport} calls={calls[key]} "
                                f"recent(canvas,requested,content,visible,bars)={list(recent[key])}")
            return layout(viewport, event)

        def trace_reveal(viewport, widget, corrections=2):
            key = "reveal", viewport
            calls[key] += 1
            recent[key].append((str(widget), corrections, viewport.canvas.xview(), viewport.canvas.yview()))
            if calls[key] in (100, 1000) or calls[key] % 10000 == 0:
                self.checkpoint(f"reveal {viewport} calls={calls[key]} "
                                f"recent(widget,corrections,xview,yview)={list(recent[key])}")
            return reveal(viewport, widget, corrections)

        for method, traced in (("layout", trace_layout), ("reveal", trace_reveal)):
            tracing = patch.object(ScrollablePage, method, traced)
            tracing.start()
            self.addCleanup(tracing.stop)

        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        settings = patch.object(config, "CONFIG", Path(home.name) / "config")
        settings.start()
        self.addCleanup(settings.stop)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        update = self.root.update

        def trace_update():
            self.checkpoint("update begin")
            result = update()
            self.checkpoint("update end")
            return result

        self.root.update = trace_update
        self.checkpoint("constructing App")
        self.app = gui.App(self.root, None)
        self.checkpoint("App constructed")
        self.root.update()
        self.checkpoint("setup complete")

    def buttons(self, parent):
        found = {}
        for widget in parent.winfo_children():
            if widget.winfo_class() == "TButton":
                found[widget.cget("text")] = widget
            found.update(self.buttons(widget))
        return found

    def assert_reachable(self, page, labels):
        buttons = self.buttons(page)
        for label in labels:
            with self.subTest(action=label):
                self.checkpoint(f"focus {label}")
                button = buttons[label]
                button.focus_force()
                self.root.update()
                self.assertTrue(button.winfo_ismapped())
                viewport = page.canvas
                x = button.winfo_rootx() - viewport.winfo_rootx()
                y = button.winfo_rooty() - viewport.winfo_rooty()
                self.assertGreaterEqual(x, 0)
                self.assertGreaterEqual(y, 0)
                self.assertLessEqual(x + button.winfo_width(), viewport.winfo_width())
                self.assertLessEqual(y + button.winfo_height(), viewport.winfo_height())

    def test_required_and_optional_system_actions_fit_or_scroll_into_view(self):
        app = self.app
        app.hub.select(app.help)
        app.help_tabs.select(app.setup.pane)
        for width, height in ((900, 690), (760, 610)):
            with self.subTest(size=(width, height)):
                self.root.geometry(f"{width}x{height}")
                self.root.update()
                self.assert_reachable(app.setup.pane, (
                    "Check again", "Install missing packages", "Copy terminal command",
                    "Check Decky", "Decky install / recovery", "Button Buddy plugin guide"))

    def test_resume_actions_and_save_remain_reachable_with_full_display_options(self):
        app = self.app
        app.open_settings("After resume")
        app.action.set("Temporarily switch resolution or refresh rate")
        app.display_options()
        for width, height in ((900, 690), (760, 610)):
            with self.subTest(size=(width, height)):
                self.root.geometry(f"{width}x{height}")
                self.root.update()
                self.assert_reachable(app.pages["After resume"], (
                    "Check status", "Test resume actions", "Find displays", "Save settings", "Reload settings"))

    def test_controller_and_recovery_actions_remain_reachable(self):
        for title, labels in (("USB & receiver", ("Turn USB wake on", "Save current choice", "Restore previous settings",
                                                 "Apply trigger", "Turn off controller refresh")),
                              ("Recovery", ("Save setup for login", "Repair now", "Turn off login repair"))):
            self.app.open_settings(title)
            self.root.geometry("760x610")
            self.root.update()
            self.assert_reachable(self.app.pages[title], labels)

    def test_guided_wake_and_tv_actions_fit_or_scroll_into_view(self):
        from tests.test_usb_wake_gui import device

        self.app.zoom.set_percent(100)
        for width, height in ((900, 690), (760, 610)):
            self.root.geometry(f"{width}x{height}")
            for step, labels in ((1, ("Refresh devices", "Restore previous settings")),
                                 (2, ("Apply TV & Steam setup", "Optional Xbox + X shortcut")),
                                 (3, ("Try suspend", "Launch Steam Big Picture"))):
                with self.subTest(size=(width, height), step=step):
                    self.checkpoint(f"guided size={width}x{height} step={step}")
                    if step == 1:
                        self.app.quick.wake.show(device(managed=True, manageable=False,
                                                        reason="Restore the interrupted wake change first."))
                    self.app.quick.go(step, check=False)
                    self.root.update()
                    # Disabled controls still need to be visible, so reveal
                    # directly rather than relying on focus to enter them.
                    for label in labels:
                        self.checkpoint(f"guided reveal {label}")
                        button = self.buttons(self.app.quick.content)[label]
                        self.app.quick.content.reveal(button)
                        self.root.update()
                        viewport = self.app.quick.content.canvas
                        y = button.winfo_rooty() - viewport.winfo_rooty()
                        self.assertGreaterEqual(y, 0)
                        self.assertLessEqual(y + button.winfo_height(), viewport.winfo_height())
                    self.assertTrue(self.app.quick.next.winfo_ismapped())
