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
        for name in ("root", "usb", "refresh_trigger", "trigger_apply", "report_text", "notice", "run", "scan_usb",
                     "all_usb", "wake_controls", "zoom", "quick"):
            setattr(self.view, name, Mock())
        self.view.all_usb.get.return_value = "0"
        self.view.busy = False
        self.view.usb.selection.return_value = ("1-9",)
        self.view.usb.selection_set.side_effect = lambda port: setattr(
            self.view.usb.selection, "return_value", (port,))
        self.view.usb.delete.side_effect = lambda *rows: setattr(
            self.view.usb.selection, "return_value", ())
        self.view.usb_data = {"1-9": {"port": "1-9", "id": "2dc8:2031", "gamepads": ["js0"], "inputs": ["event1"],
                                    "parents": [], "xpad_candidate": False}}
        self.view.usb_problems = []
        self.view.controller_unit = {"state": "pristine", "id": "2dc8:2031", "trigger": "connect"}
        self.view.refresh_trigger.set.side_effect = lambda value: setattr(
            self.view.refresh_trigger.get, "return_value", value)
        self.view.run.side_effect = lambda label, work, done: done(work())

    def test_selection_shows_saved_trigger_and_changes_nothing_until_apply(self):
        with patch.object(self.module, "command") as command:
            self.view.show_usb(None)
            self.assertEqual(self.view.refresh_trigger.get(), "Controller reconnects")
            self.assertIn("Saved TV trigger: controller reconnects", self.view.report_text.call_args.args[0])
            self.view.refresh_trigger.set("First Xbox/Guide/Home tap after connection")
            self.view.select_trigger()
            command.assert_not_called()
            self.view.run.assert_not_called()
            with patch.object(self.module.messagebox, "askyesno", return_value=True) as confirm:
                self.view.enable_reconnect()
            self.assertEqual(confirm.call_args.kwargs["default"], "no")
            command.assert_called_once_with("reconnect", "enable", "--id", "2dc8:2031",
                                            "--port", "1-9", "--trigger", "xbox", "--apply")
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

    def test_same_id_on_another_port_is_not_shown_as_the_saved_receiver(self):
        self.view.controller_unit["port"] = "1-11.2"
        self.view.show_usb(None)
        self.assertEqual(self.view.refresh_trigger.get(), "Choose a trigger")
        self.assertIn("saved TV watcher uses USB port 1-11.2", self.view.report_text.call_args.args[0])
        self.assertNotIn("Saved TV trigger:", self.view.report_text.call_args.args[0])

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
        self.view.refresh_trigger.set("First Xbox/Guide/Home tap after connection")
        with patch.object(self.module, "command") as command, \
                patch.object(self.module.messagebox, "askyesno", return_value=False):
            self.view.enable_reconnect()
            command.assert_not_called()
        self.assertEqual(self.view.controller_unit["trigger"], "connect")

    def test_successful_enable_is_preserved_when_device_refresh_fails(self):
        del self.view.scan_usb
        self.view.usb.get_children.return_value = ("1-9",)
        self.view.refresh_trigger.set("First Xbox/Guide/Home tap after connection")
        observed = {"state": "pristine", "id": "2dc8:2031", "trigger": "xbox"}
        with patch.object(self.module, "command", side_effect=("", RuntimeError("USB scan unavailable"))) as command, \
                patch.object(self.module.reconnect, "inspect_unit", return_value=observed) as inspect, \
                patch.object(self.module.messagebox, "askyesno", return_value=True):
            self.view.enable_reconnect()
        self.assertEqual(command.call_args_list[0].args, (
            "reconnect", "enable", "--id", "2dc8:2031", "--port", "1-9", "--trigger", "xbox", "--apply"))
        inspect.assert_called_once()
        self.assertEqual(self.view.controller_unit, observed)
        self.assertEqual(self.view.usb_data, {})
        self.assertEqual(self.view.refresh_trigger.get(), "Choose a trigger")
        self.view.trigger_apply.state.assert_called_with(["disabled"])
        self.assertIn("Controller refresh updated.", self.view.notice.call_args.args[0])
        self.assertIn("could not be refreshed", self.view.notice.call_args.args[0])
        self.assertIn("USB scan unavailable", self.view.report_text.call_args.args[0])
        self.assertIn("Saved TV trigger: First Xbox/Guide/Home tap", self.view.report_text.call_args.args[0])

    def test_successful_disable_is_preserved_when_followup_reads_both_fail(self):
        del self.view.scan_usb
        self.view.usb.get_children.return_value = ("1-9",)
        self.view.usb.selection.return_value = ()
        with patch.object(self.module, "command", side_effect=("", RuntimeError("USB scan unavailable"))) as command, \
                patch.object(self.module.reconnect, "inspect_unit", side_effect=OSError("Cannot read watcher")), \
                patch.object(self.module.messagebox, "askyesno", return_value=True):
            self.view.disable_reconnect()
        self.assertEqual(command.call_args_list[0].args, ("reconnect", "disable", "--apply"))
        self.assertEqual(self.view.controller_unit, {"state": "unknown", "id": None, "trigger": None})
        self.assertEqual(self.view.usb_data, {})
        self.view.trigger_apply.state.assert_called_with(["disabled"])
        self.assertIn("Controller refresh turned off.", self.view.notice.call_args.args[0])
        self.assertIn("could not be refreshed", self.view.notice.call_args.args[0])
        self.assertIn("Cannot read watcher", self.view.report_text.call_args.args[0])

    def test_clearing_a_stale_selection_cannot_replace_completion_notice(self):
        self.view.usb.selection.return_value = ()
        self.view.show_usb(None)
        self.view.notice.assert_not_called()
        self.view.report_text.assert_not_called()

    def test_read_failure_survives_the_queued_selection_refresh(self):
        del self.view.scan_usb
        self.view.usb.get_children.return_value = ("1-9",)
        device = {**self.view.usb_data["1-9"], "port": "1-9", "name": "Controller",
                  "drivers": ["xpad"], "wakeup": "enabled"}
        with patch.object(self.module, "command", return_value=[device]), \
                patch.object(self.module.reconnect, "inspect_unit", side_effect=OSError("Cannot read watcher")):
            self.view.scan_usb("Controller refresh updated.")
        notice = self.view.notice.call_args.args[0]
        self.view.show_usb(None)
        self.assertIn("Cannot read watcher", self.view.report_text.call_args.args[0])
        self.assertEqual(self.view.notice.call_args.args[0], notice)
        self.assertIn("Controller refresh updated.", notice)

    def test_guided_setup_passes_only_the_explicit_port_and_identity(self):
        with patch.object(self.module, "command") as command:
            self.view.guided_setup()
        self.view.quick.start_with_device.assert_called_once_with("1-9", "2dc8:2031")
        self.view.run.assert_not_called()
        command.assert_not_called()
        self.view.root.clipboard_append.assert_not_called()

    def test_guided_setup_requires_current_selected_inventory(self):
        for selected, devices in (((), self.view.usb_data), (("1-10",), self.view.usb_data),
                                  (("1-9",), {"1-9": {"port": "1-10", "id": "2dc8:2031"}}),
                                  (("1-9",), {"1-9": {"port": "1-9", "id": ""}})):
            with self.subTest(selected=selected, devices=devices):
                self.view.notice.reset_mock()
                self.view.usb.selection.return_value = selected
                self.view.usb_data = devices
                self.view.guided_setup()
                self.view.quick.start_with_device.assert_not_called()
                self.view.run.assert_not_called()
                self.assertTrue(self.view.notice.called)

    def test_guided_setup_cannot_start_while_another_action_is_busy(self):
        self.view.busy = True
        self.view.guided_setup()
        self.view.usb.selection.assert_not_called()
        self.view.quick.start_with_device.assert_not_called()

    def test_driver_guidance_keeps_setup_inside_the_app(self):
        self.view.usb_data["1-9"].update(xpad_candidate=True, gamepads=[])
        with patch.object(self.module, "command") as command:
            self.view.show_usb(None)
        report = self.view.report_text.call_args.args[0]
        self.assertIn("Choose Guided setup", report)
        self.assertNotIn("terminal", report)
        self.assertNotIn("--apply", report)
        command.assert_not_called()

    def test_refresh_requires_a_new_choice_if_device_is_missing_or_replaced(self):
        original = dict(self.view.usb_data["1-9"], name="Receiver", drivers=["xpad"], wakeup="enabled")
        self.view.usb.get_children.return_value = ("1-9",)
        for selection, observed in (((), [original]),
                                    (("1-9",), [dict(original, port="1-10")]),
                                    (("1-9",), [dict(original, id="2dc8:3109")])):
            with self.subTest(selection=selection, observed=observed):
                self.view.usb.selection.return_value = selection
                self.view.usb_data = {"1-9": original}
                self.view.usb.selection_set.reset_mock()
                with patch.object(self.module, "command", return_value=observed), \
                        patch.object(self.module.reconnect, "inspect_unit", return_value=self.view.controller_unit):
                    self.module.DevicePages.scan_usb(self.view)
                self.view.usb.selection_set.assert_not_called()
                self.assertEqual(self.view.usb.selection(), ())
                self.view.wake_controls.show.assert_called_with(None)
                self.view.trigger_apply.state.assert_called_with(["disabled"])
                self.assertIn("Select your controller or adapter", self.view.report_text.call_args.args[0])

    def test_refresh_preserves_the_explicit_identity_among_matching_receivers(self):
        selected = dict(self.view.usb_data["1-9"], name="Receiver", drivers=["xpad"], wakeup="enabled")
        self.view.usb.get_children.return_value = ("1-9",)
        with patch.object(self.module, "command", return_value=[dict(selected, port="1-10"), selected]), \
                patch.object(self.module.reconnect, "inspect_unit", return_value=self.view.controller_unit):
            self.module.DevicePages.scan_usb(self.view)
        self.view.usb.selection_set.assert_called_once_with("1-9")
        self.view.wake_controls.show.assert_called_once_with(selected)
