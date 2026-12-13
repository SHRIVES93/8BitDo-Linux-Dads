"""Choosing a trigger is separate from applying it or disabling the watcher."""
import unittest
from unittest.mock import Mock, patch


class ReceiverCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import devices
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.module = devices
        self.view = devices.DevicePages.__new__(devices.DevicePages)
        for name in ("root", "usb", "refresh_trigger", "trigger_apply", "report_text", "notice", "run", "scan_usb"):
            setattr(self.view, name, Mock())
        self.view.busy = False
        self.view.usb.selection.return_value = ("1-9",)
        self.view.usb_data = {"1-9": {"id": "2dc8:2031", "gamepads": ["js0"], "inputs": ["event1"],
                                    "parents": [], "xpad_candidate": False}}
        self.view.controller_unit = {"state": "pristine", "id": "2dc8:2031", "trigger": "connect"}
        self.view.refresh_trigger.set.side_effect = lambda value: setattr(
            self.view.refresh_trigger.get, "return_value", value)
        self.view.run.side_effect = lambda label, work, done: done(work())

    def test_selection_shows_saved_trigger_and_changes_nothing_until_apply(self):
        with patch.object(self.module, "command") as command:
            self.view.show_usb(None)
            self.assertEqual(self.view.refresh_trigger.get(), "Controller reconnects")
            self.assertIn("Saved TV trigger: controller reconnects", self.view.report_text.call_args.args[0])
            self.view.refresh_trigger.set("First Xbox tap after connection")
            self.view.select_trigger()
            command.assert_not_called()
            self.view.run.assert_not_called()
            with patch.object(self.module.messagebox, "askyesno", return_value=True) as confirm:
                self.view.enable_reconnect()
            self.assertEqual(confirm.call_args.kwargs["default"], "no")
            command.assert_called_once_with("reconnect", "enable", "--id", "2dc8:2031",
                                            "--trigger", "xbox", "--apply")
            self.view.scan_usb.assert_called_once()

    def test_disable_needs_confirmation_but_not_connected_hardware(self):
        self.view.usb.selection.return_value = ()
        self.view.usb_data.clear()
        with patch.object(self.module, "command") as command, \
                patch.object(self.module.messagebox, "askyesno", return_value=False) as confirm:
            self.view.disable_reconnect()
            command.assert_not_called()
            confirm.return_value = True
            self.view.disable_reconnect()
            command.assert_called_once_with("reconnect", "disable", "--apply")
            self.view.usb.selection.assert_not_called()

    def test_foreign_service_cannot_be_enabled_through_selector(self):
        self.view.controller_unit = {"state": "foreign", "id": None, "trigger": None}
        self.view.refresh_trigger.set("Controller reconnects")
        with patch.object(self.module, "command") as command, \
                patch.object(self.module.messagebox, "askyesno") as confirm:
            self.view.select_trigger()
            self.view.trigger_apply.state.assert_called_with(["disabled"])
            self.view.enable_reconnect()
            command.assert_not_called()
            confirm.assert_not_called()

    def test_cancelled_apply_preserves_saved_trigger(self):
        self.view.refresh_trigger.set("First Xbox tap after connection")
        with patch.object(self.module, "command") as command, \
                patch.object(self.module.messagebox, "askyesno", return_value=False):
            self.view.enable_reconnect()
            command.assert_not_called()
        self.assertEqual(self.view.controller_unit["trigger"], "connect")
