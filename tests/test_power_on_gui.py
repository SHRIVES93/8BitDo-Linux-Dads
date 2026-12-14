"""Motherboard guidance cannot certify a receiver or change wake preferences."""
from contextlib import ExitStack
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


def assessment(status="documented"):
    return {
        "schema": 1, "status": status,
        "title": {"documented": "Motherboard support documented",
                  "unsupported": "Manufacturer rules out shutdown wake",
                  "unknown": "Shutdown support is not yet known"}[status],
        "summary": "Fixture manufacturer documentation; no physical receiver test has been performed.",
        "identity": {"sys_vendor": "Fixture", "product_name": "Fixture desktop",
                     "product_version": None, "board_vendor": "Fixture", "board_name": "Example board",
                     "board_version": "1.0", "bios_vendor": "Fixture", "bios_version": "B12",
                     "bios_date": "12/01/2026"},
        "profile": "fixture" if status != "unknown" else None,
        "bios_scope": "The manufacturer does not specify a BIOS version range.",
        "settings": ["Enable the documented USB S5 wake option."] if status == "documented" else [],
        "limitations": ["The receiver and USB path still need their own power-on test."],
        "sources": [{"title": "Fixture manufacturer manual", "url": "https://example.com/manual"}]
                   if status != "unknown" else [],
        "firmware_settings": "not_checked", "receiver": "unverified",
    }


class PowerOnGuidanceTests(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import power_on
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.module = power_on

    def test_unknown_offers_current_settings_test_without_inventing_bios_steps(self):
        text = self.module.guidance(assessment("unknown"))
        self.assertNotIn("Documented BIOS steps", text)
        self.assertIn("try your current settings", text)
        self.assertIn("does not prove the motherboard", text)
        self.assertIn("result is not recorded automatically", text)
        self.assertIn("Try suspend is a different test", text)
        self.assertIn("power button", text)

    def test_supported_board_still_has_unchecked_firmware_and_receiver(self):
        data = assessment()
        text = self.module.guidance(data)
        for required in (data["bios_scope"], data["settings"][0], data["sources"][0]["url"],
                         "Current firmware settings: not checked", "receiver still needs its own test",
                         "Steam Input shortcut cannot run while the PC is off",
                         "A lit receiver or restored TV picture alone", "keep standby power available",
                         "For a desktop, leave its power supply plugged in and switched on"):
            self.assertIn(required, text)
        self.assertEqual(data["firmware_settings"], "not_checked")
        self.assertEqual(data["receiver"], "unverified")

    def test_negative_recommends_separate_sleep_test_without_shutdown_trial(self):
        text = self.module.guidance(assessment("unsupported"))
        self.assertIn("Test & finish", text)
        self.assertIn("whether this controller can wake the PC from sleep", text)
        self.assertNotIn("Optional shutdown test", text)
        self.assertNotIn("Choose Shut Down", text)

    def test_missing_board_identifiers_use_system_or_unknown_without_inventing_model(self):
        self.assertEqual(self.module.hardware_label({}),
                         "Motherboard: not reported by this system\nBIOS: not reported")
        text = self.module.hardware_label({"sys_vendor": "Fixture", "product_name": "Model 2",
                                           "bios_version": "B7"})
        self.assertEqual(text, "System: Fixture Model 2\nBIOS: B7")

    def test_system_match_and_board_revision_stay_visible_together(self):
        identity = assessment()["identity"]
        text = self.module.hardware_label(identity)
        self.assertIn("System: Fixture Fixture desktop", text)
        self.assertIn("Motherboard: Fixture Example board · revision 1.0", text)
        self.assertIn("BIOS: B12 · 12/01/2026", text)
        self.assertEqual(self.module.hardware_label({"board_version": "1.1"}),
                         "Motherboard revision: 1.1 · model not reported\nBIOS: not reported")

    def test_selection_and_disclosure_are_read_only_and_never_infer_a_receiver_pass(self):
        from src.button_buddy import config
        from tests.test_usb_wake_gui import configured, device

        module = self.module
        with ExitStack() as stack:
            report = stack.enter_context(patch.object(module.power_on, "report", return_value=assessment()))
            for name in ("Frame", "Label", "Separator"):
                factory = stack.enter_context(patch.object(module.ttk, name))
                factory.return_value.master = None
            stack.enter_context(patch.object(module, "button", return_value=Mock()))
            stack.enter_context(patch.object(module, "row", return_value=Mock()))
            run = stack.enter_context(patch("subprocess.run"))
            launch = stack.enter_context(patch("subprocess.Popen"))
            save = stack.enter_context(patch.object(config, "save"))
            card = module.PowerOnCard(Mock())
            for selected in (configured("1-9.2"), device("1-9.3"), None):
                with self.subTest(selection=selected):
                    card.show_device(selected)
                    text = card.receiver.configure.call_args.kwargs["text"]
                    self.assertIn("not tested", text)
                    if selected:
                        self.assertIn(selected["port"], text)
                        self.assertIn(selected["id"], text)
                    else:
                        self.assertNotIn("1-9.3", text)
                    card.toggle_details()
                    self.assertTrue(card.expanded)
                    card.toggle_details()
                    self.assertFalse(card.expanded)
            report.assert_called_once_with()
            run.assert_not_called()
            launch.assert_not_called()
            save.assert_not_called()


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class PowerOnCardTests(unittest.TestCase):
    def setUp(self):
        import faulthandler
        from src.button_buddy import config, gui, power_on

        faulthandler.dump_traceback_later(30, exit=True)
        self.addCleanup(faulthandler.cancel_dump_traceback_later)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        home = self.stack.enter_context(tempfile.TemporaryDirectory())
        self.settings = Path(home) / "config"
        self.stack.enter_context(patch.object(config, "CONFIG", self.settings))
        self.report = self.stack.enter_context(patch.object(power_on, "report", return_value=assessment()))
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = gui.App(self.root, None)
        # Home now starts with controller identification. Open the connection
        # guide's wake step before checking its visible power-on controls.
        self.app.controllers.open_setup()
        self.app.quick.go(1, check=False)
        self.app.zoom.set_percent(100)
        self.root.attributes("-zoomed", False)
        self.root.geometry("900x690")
        self.root.update()

    def layout_state(self, card):
        def geometry(widget):
            return {"bounds": widget.winfo_geometry(), "manager": widget.winfo_manager(),
                    "mapped": widget.winfo_ismapped(), "viewable": widget.winfo_viewable(),
                    "requested": (widget.winfo_reqwidth(), widget.winfo_reqheight())}

        canvas = self.app.quick.content.canvas
        return {"expanded": card.expanded, "body": geometry(card.body), "pane": geometry(card.pane),
                "detail": geometry(card.detail), "wrap": card.detail.cget("wraplength"),
                "toggle": geometry(card.toggle), "toggle_state": card.toggle.state(),
                "wake_pane": geometry(self.app.quick.wake.pane),
                "content": geometry(self.app.quick.content.content),
                "viewport": geometry(canvas), "view": (canvas.xview(), canvas.yview())}

    def reveal_toggle(self, card):
        # An off-screen button can be invoked programmatically before Tk has
        # allocated its content. Exercise the reachable control, as a player does.
        card.toggle.focus_force()
        self.root.update()
        self.app.quick.content.reveal(card.toggle)
        self.root.update()
        self.assertTrue(card.toggle.winfo_viewable(), self.layout_state(card))
        viewport = self.app.quick.content.canvas
        y = card.toggle.winfo_rooty() - viewport.winfo_rooty()
        self.assertGreaterEqual(y, 0, self.layout_state(card))
        self.assertLessEqual(y + card.toggle.winfo_height(), viewport.winfo_height(), self.layout_state(card))

    def assert_guidance_reflowed(self, card):
        self.assertTrue(card.body.winfo_ismapped(), self.layout_state(card))
        self.assertGreaterEqual(card.detail.winfo_height(), card.detail.winfo_reqheight(), self.layout_state(card))
        self.assertAlmostEqual(float(card.detail.cget("wraplength")),
                               max(160, card.detail.winfo_width() - 4), delta=1,
                               msg=self.layout_state(card))

    def assert_guidance_bottom_reachable(self, card):
        from tkinter import font, ttk

        actual_font = card.detail.cget("font") or ttk.Style(self.root).lookup("TLabel", "font")
        line_height = font.Font(root=self.root, font=actual_font).metrics("linespace")
        self.app.quick.content.canvas.yview_moveto(1)
        self.root.update()
        # At large zoom the outer footer extends below the inner viewport.
        # Its maximum scroll position can pass the guidance entirely. Move
        # only far enough to reveal the last line, using the existing extent.
        outer = self.app.zoom.canvas
        bottom = card.detail.winfo_rooty() + card.detail.winfo_height() - outer.winfo_rooty()
        top = bottom - line_height
        movement = top - 8 if top < 8 else max(0, bottom - outer.winfo_height() + 8)
        region = tuple(map(float, self.root.tk.splitlist(outer.cget("scrollregion"))))
        outer.yview_moveto((outer.canvasy(0) + movement - region[1]) / (region[3] - region[1]))
        self.root.update()
        for viewport in (self.app.quick.content.canvas, self.app.zoom.canvas):
            bottom = card.detail.winfo_rooty() + card.detail.winfo_height() - viewport.winfo_rooty()
            self.assertGreaterEqual(bottom - line_height, 0, self.layout_state(card))
            self.assertLessEqual(bottom, viewport.winfo_height(), self.layout_state(card))

    def test_automatic_guidance_keeps_selected_sleep_wake_action_available_for_every_verdict(self):
        from src.button_buddy.gui.power_on import PowerOnCard
        from tests.test_usb_wake_gui import device

        quick = self.app.quick
        self.assertTrue(quick.wake.power_on.pane.winfo_ismapped())
        self.assertFalse(quick.wake.power_on.body.winfo_ismapped())
        self.assertIn("Example board", quick.wake.power_on.hardware.cget("text"))
        self.assertIn("Fixture desktop", quick.wake.power_on.hardware.cget("text"))
        self.assertIn("revision 1.0", quick.wake.power_on.hardware.cget("text"))
        self.assertIn("B12", quick.wake.power_on.hardware.cget("text"))
        self.assertEqual(self.report.call_count, 2)  # Home and Customize use the same component.
        with patch.object(self.app, "run") as run:
            for status in ("documented", "unsupported", "unknown"):
                with self.subTest(status=status):
                    self.report.return_value = assessment(status)
                    quick.wake.power_on.pane.destroy()
                    quick.wake.power_on = PowerOnCard(quick.wake.pane)
                    selected = device("1-9.2")
                    quick.wake.show(selected)
                    quick.target_connected = True
                    quick.navigation()
                    self.root.update()
                    self.assertEqual(quick.wake.power_on.verdict.cget("text"), assessment(status)["title"])
                    self.assertIn("not tested", quick.wake.power_on.receiver.cget("text"))
                    self.assertIn("1-9.2", quick.wake.power_on.receiver.cget("text"))
                    self.assertTrue(quick.next.instate(["!disabled"]))
                    self.assertEqual(quick.next.cget("text"), "Use this adapter and enable wake")
                    self.reveal_toggle(quick.wake.power_on)
                    quick.wake.power_on.toggle.invoke()
                    self.root.update()
                    self.assert_guidance_reflowed(quick.wake.power_on)
                    quick.wake.power_on.toggle.invoke()
            run.assert_not_called()
        self.assertFalse(self.settings.exists())

    def test_expanded_guidance_and_toggle_remain_reachable_across_zoom(self):
        from tkinter import font, ttk
        from tests.test_usb_wake_gui import device

        quick = self.app.quick
        quick.wake.show(device("1-9.2"))
        card = quick.wake.power_on
        self.root.update()
        self.reveal_toggle(card)
        card.toggle.invoke()
        original = str(card.detail.cget("text"))
        sizes = {}
        for percent in (100, 100, 150, 200, 400, 400, 100):
            with self.subTest(zoom=percent):
                self.app.zoom.set_percent(percent)
                self.root.update()
                self.reveal_toggle(card)
                self.assert_guidance_reflowed(card)
                self.assertEqual(card.detail.cget("text"), original)
                self.assertIn("1-9.2", card.receiver.cget("text"))
                self.assertEqual(card.toggle.cget("text"), "Hide power-on guidance")
                self.assertGreater(card.detail.winfo_height(), card.verdict.winfo_height(), self.layout_state(card))
                actual_font = card.detail.cget("font") or ttk.Style(self.root).lookup("TLabel", "font")
                size = font.Font(root=self.root, font=actual_font).actual("size")
                self.assertEqual(size, sizes.setdefault(percent, size))
                card.toggle.invoke()
                self.root.update()
                self.assertFalse(card.body.winfo_ismapped())
                self.assertEqual(card.toggle.cget("text"), "Show power-on guidance")
                card.toggle.invoke()
                self.root.update()
                self.assert_guidance_reflowed(card)
                self.assert_guidance_bottom_reachable(card)
        self.assertLess(sizes[100], sizes[200])
        self.assertLess(sizes[200], sizes[400])
        self.assertFalse(self.settings.exists())
