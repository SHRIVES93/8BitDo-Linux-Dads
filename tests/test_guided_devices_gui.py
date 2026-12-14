"""Guided discovery retains independent results without exposing stale actions."""
import unittest
from unittest.mock import Mock, patch

from tests.test_usb_wake_gui import device


class GuidedDeviceCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import quick_setup
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.module = quick_setup
        self.view = quick_setup.QuickSetup.__new__(quick_setup.QuickSetup)
        for name in ("app", "all_usb", "device_table", "device_info", "device_status", "wake",
                     "test_summary", "progress", "back", "next", "skip"):
            setattr(self.view, name, Mock())
        self.view.app.busy = False
        self.view.app.run.side_effect = lambda label, work, done: done(work())
        self.view.all_usb.get.return_value = "0"
        self.view.device_table.selection.return_value = ()
        self.view.device_table.get_children.return_value = ()
        self.view.device_table.selection_set.side_effect = lambda key: setattr(
            self.view.device_table.selection, "return_value", (key,))
        self.view.step = 1
        self.view.finished = False
        self.view.devices = {}

    def test_same_usb_id_on_two_ports_remains_two_independent_rows(self):
        devices = [device("1-9.1"), device("1-9.2", state="enabled")]
        self.view.device_table.selection.return_value = ("1-9.2",)
        with patch.object(self.module, "command", return_value=devices), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.scan_devices()
        self.assertEqual(set(self.view.devices), {"1-9.1", "1-9.2"})
        self.view.wake.show.assert_called_once_with(devices[1])
        self.assertEqual(self.view.device_table.insert.call_count, 2)

    def test_bluetooth_failure_cannot_hide_usb_state_or_completed_action(self):
        current = device(state="enabled")
        with patch.object(self.module, "command", return_value=[current]), \
                patch.object(self.module.bluetooth, "connected_controllers", side_effect=RuntimeError("BlueZ unavailable")):
            self.view.scan_devices("USB wake set to on.")
        self.view.wake.show.assert_called_once_with(current)
        self.view.app.notice.assert_called_once_with("USB wake set to on. Some device details could not be refreshed.")
        text = self.view.device_status.configure.call_args.kwargs["text"]
        self.assertIn("USB wake set to on.", text)
        self.assertIn("BlueZ unavailable", text)

    def test_usb_read_failure_clears_old_selection_and_preserves_connected_bluetooth(self):
        self.view.devices = {"1-9": device()}
        connected = {"name": "Controller", "address": "AA:BB:CC:DD:EE:FF", "adapter": "hci1"}
        with patch.object(self.module, "command", side_effect=RuntimeError("USB unavailable")), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[connected]):
            self.view.scan_devices()
        self.assertNotIn("1-9", self.view.devices)
        self.assertEqual(len(self.view.devices), 1)
        self.view.wake.show.assert_called_once_with(None)
        self.assertIn("adapter", self.view.device_info.configure.call_args.kwargs["text"])

    def test_fallback_is_explicit_and_unknown_wake_is_not_off(self):
        self.view.all_usb.get.return_value = "1"
        unknown = {**device(state="unavailable"), "kind": "usb"}
        with patch.object(self.module, "command", return_value=[unknown]) as command, \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.scan_devices()
        command.assert_called_once_with("devices", "--all", "--json", as_json=True)
        values = self.view.device_table.insert.call_args.kwargs["values"]
        self.assertIn("Other USB device", values)
        self.assertIn("Unavailable", values)

    def test_both_failed_reads_disable_stale_wake_actions(self):
        self.view.devices = {"1-9": device()}
        with patch.object(self.module, "command", side_effect=RuntimeError("USB unavailable")), \
                patch.object(self.module.bluetooth, "connected_controllers", side_effect=RuntimeError("BlueZ unavailable")):
            self.view.scan_devices()
        self.assertEqual(self.view.devices, {})
        self.view.wake.show.assert_called_once_with(None)
        text = self.view.device_status.configure.call_args.kwargs["text"]
        self.assertIn("USB unavailable", text)
        self.assertIn("BlueZ unavailable", text)
        self.assertIn("incomplete", self.view.app.notice.call_args.args[0])
