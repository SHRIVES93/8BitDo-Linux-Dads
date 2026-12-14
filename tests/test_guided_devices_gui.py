"""Guided discovery retains independent results without exposing stale actions."""
import unittest
from unittest.mock import Mock, call, patch

from tests.test_usb_wake_gui import configured, device, hub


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
                     "test_summary", "progress", "back", "next", "skip", "skip_wake", "wake_summary",
                     "device_retry", "other_usb", "outcomes", "submit", "retry", "change_device"):
            setattr(self.view, name, Mock())
        self.view.app.busy = False
        self.view.app.run.side_effect = lambda label, work, done: done(work())
        self.view.all_usb.get.return_value = "0"
        self.view.all_usb.set.side_effect = lambda value: setattr(self.view.all_usb.get, "return_value", value)
        self.view.device_table.selection.return_value = ()
        self.view.device_table.get_children.return_value = ()
        self.view.device_table.selection_set.side_effect = lambda key: setattr(
            self.view.device_table.selection, "return_value", (key,))
        self.view.device_table.delete.side_effect = lambda *keys: setattr(
            self.view.device_table.selection, "return_value", ())
        self.view.step = 1
        self.view.finished = False
        self.view.devices = {}
        self.view.wake_failure = ""
        self.view.plan = None
        self.view.target = None
        self.view.target_connected = False
        self.view.observed_wake = None
        self.view.observed_tv = None
        self.view.wake.device = None
        self.view.wake.show.side_effect = lambda selected: setattr(self.view.wake, "device", selected)

    def select(self, selected):
        self.view.devices[selected["port"]] = selected
        self.view.device_table.selection.return_value = (selected["port"],)
        self.view.select_device()
        self.view.wake.show.reset_mock()

    def flow(self, result=None, error=None):
        self.view.go = Mock(side_effect=lambda step, **kwargs: setattr(self.view, "step", step))
        self.view.wake.enable_setup.side_effect = lambda done: done(error, "Checking wake settings…")
        return patch.object(self.module, "command", return_value=result)

    def test_same_usb_id_on_two_ports_remains_two_independent_rows(self):
        devices = [device("1-9.1"), device("1-9.2", state="enabled")]
        self.select(devices[1])
        with patch.object(self.module, "command", return_value=devices), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.scan_devices()
        self.assertEqual(set(self.view.devices), {"1-9.1", "1-9.2"})
        self.view.wake.show.assert_called_once_with(devices[1])
        self.assertEqual(self.view.device_table.insert.call_count, 2)

    def test_bluetooth_failure_cannot_hide_usb_state_or_completed_action(self):
        current = device(state="enabled")
        self.select(current)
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

    def test_first_scan_waits_for_an_explicit_adapter_selection(self):
        with patch.object(self.module, "command", return_value=[device(), device("1-10")]) as read, \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.scan_devices()
            self.view.forward()
        self.view.device_table.selection_set.assert_not_called()
        self.view.wake.enable_setup.assert_not_called()
        self.view.next.state.assert_called_with(["disabled"])
        read.assert_called_once_with("devices", "--json", as_json=True)

    def test_selection_alone_explains_off_and_does_not_apply(self):
        selected = device("1-9.2")
        self.select(selected)
        self.view.next.configure.assert_called_with(text="Use this adapter and enable wake")
        self.view.next.state.assert_called_with(["!disabled"])
        self.view.wake.enable_setup.assert_not_called()
        self.view.app.run.assert_not_called()

    def test_one_action_verifies_exact_selected_adapter_before_advancing(self):
        selected = device("1-8.2", parents=[hub()])
        self.select(selected)
        ready = configured("1-8.2", parents=[hub(state="enabled")], include_parents=True)
        with self.flow([device("1-9"), ready]), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.forward()
        self.view.wake.enable_setup.assert_called_once()
        self.assertEqual(self.view.go.call_args_list, [call(1, check=False), call(2)])
        self.assertEqual(self.view.device_table.selection(), ("1-8.2",))
        self.assertIn("enabled and saved", self.view.wake_summary.configure.call_args.kwargs["text"])
        self.assertIn("1-8.2", self.view.wake_summary.configure.call_args.kwargs["text"])

    def test_live_on_but_unsaved_adapters_are_offered_save_and_verified(self):
        self.select(device(state="enabled"))
        self.view.next.configure.assert_called_with(text="Use this adapter and save wake")
        with self.flow([configured()]), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.forward()
        self.assertEqual(self.view.step, 2)

    def test_helper_exit_success_without_saved_on_state_stays_on_wake_step(self):
        for observed in (device(), device(state="enabled"),
                         configured(parents=[hub()], include_parents=True)):
            with self.subTest(observed=observed):
                self.select(device())
                self.view.step = 1
                with self.flow([observed]), patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
                    self.view.forward()
                self.view.go.assert_called_once_with(1, check=False)
                self.assertEqual(self.view.step, 1)
                self.assertIn("Wake setup incomplete", self.view.device_status.configure.call_args.kwargs["text"])

    def test_cancelled_auth_stays_actionable_even_if_old_saved_state_was_on(self):
        self.select(configured())
        with self.flow([configured()], "Administrator approval was cancelled."), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.forward()
        self.view.go.assert_called_once_with(1, check=False)
        self.view.next.state.assert_called_with(["!disabled"])
        text = self.view.device_status.configure.call_args.kwargs["text"]
        self.assertIn("cancelled", text)
        self.assertNotIn("enabled and saved", text)

    def test_unplug_or_replacement_does_not_select_another_receiver_or_advance(self):
        for devices in ([device("1-10")], [{**device(), "id": "045e:02ea"}]):
            with self.subTest(devices=devices):
                self.select(device())
                self.view.step = 1
                with self.flow(devices), patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
                    self.view.forward()
                self.view.go.assert_called_once_with(1, check=False)
                self.assertIsNone(self.view.wake.device)
                self.assertEqual(self.view.device_table.selection(), ())
                self.view.next.state.assert_called_with(["disabled"])

    def test_busy_selection_change_cannot_retarget_completion(self):
        original = device("1-9.2")
        self.select(original)
        self.view.go = Mock(side_effect=lambda step, **kwargs: setattr(self.view, "step", step))
        pending = []
        self.view.wake.enable_setup.side_effect = lambda done: pending.append(done)
        self.view.forward()
        self.view.app.busy = True
        self.view.devices["1-9.3"] = device("1-9.3")
        self.view.device_table.selection.return_value = ("1-9.3",)
        self.view.select_device()
        self.assertEqual(self.view.wake.device["port"], "1-9.2")
        self.view.app.busy = False
        with patch.object(self.module, "command", return_value=[configured("1-9.2"), device("1-9.3")]), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            pending[0](None, "Checking wake settings…")
        self.assertEqual(self.view.device_table.selection(), ("1-9.2",))
        text = self.view.wake_summary.configure.call_args.kwargs["text"]
        self.assertIn("1-9.2", text)
        self.assertNotIn("1-9.3", text)

    def test_bluetooth_failure_does_not_block_verified_usb_action(self):
        self.select(device())
        with self.flow([configured()]), \
                patch.object(self.module.bluetooth, "connected_controllers", side_effect=RuntimeError("BlueZ unavailable")):
            self.view.forward()
        self.assertEqual(self.view.step, 2)
        self.assertIn("enabled and saved", self.view.wake_summary.configure.call_args.kwargs["text"])
        self.assertIn("BlueZ unavailable", self.view.device_status.configure.call_args.kwargs["text"])

    def test_failed_post_apply_usb_read_cannot_advance_or_claim_disconnection(self):
        self.select(device())
        with self.flow() as read, \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            read.side_effect = RuntimeError("USB sysfs read failed")
            self.view.forward()
        self.view.go.assert_called_once_with(1, check=False)
        text = self.view.device_status.configure.call_args.kwargs["text"]
        self.assertIn("settings could not be read", text)
        self.assertIn("USB sysfs read failed", text)
        self.assertNotIn("no longer connected", text)
        self.view.next.state.assert_called_with(["disabled"])

    def test_bluetooth_controller_targets_only_its_mapped_matching_usb_adapter(self):
        first = {**device("1-7"), "kind": "bluetooth", "id": "8087:0026"}
        second = {**device("1-8"), "kind": "bluetooth", "id": "0bda:8771"}
        controller = {"kind": "bluetooth-controller", "name": "Bluetooth controller", "adapter": "hci1",
                      "usb_port": "1-8", "usb_id": "0bda:8771"}
        self.view.devices = {"1-7": first, "1-8": second, "controller": controller}
        self.view.device_table.selection.return_value = ("controller",)
        self.view.select_device()
        self.view.wake.show.assert_called_once_with(second)
        self.assertIn("hci1", self.view.device_info.configure.call_args.kwargs["text"])
        self.assertIn("1-8", self.view.device_info.configure.call_args.kwargs["text"])
        self.view.wake.enable_setup.assert_not_called()
        second["id"] = "ffff:0001"
        self.view.select_device()
        self.view.wake.show.assert_called_with(None)
        self.view.next.state.assert_called_with(["disabled"])

    def test_non_usb_bluetooth_radio_cannot_be_matched_by_adapter_order(self):
        self.view.devices = {"1-7": {**device("1-7"), "kind": "bluetooth"},
                             "controller": {"kind": "bluetooth-controller", "name": "Controller", "adapter": "hci0"}}
        self.view.device_table.selection.return_value = ("controller",)
        self.view.select_device()
        self.view.wake.show.assert_called_with(None)
        self.assertIn("built-in radio", self.view.device_info.configure.call_args.kwargs["text"])
        self.view.next.state.assert_called_with(["disabled"])

    def test_skip_is_explicit_and_does_not_apply_usb_settings(self):
        self.view.go = Mock()
        self.select(device())
        self.view.skip_usb_wake()
        self.view.go.assert_called_once_with(2)
        self.view.wake.enable_setup.assert_not_called()
        self.assertIn("skipped", self.view.wake_summary.configure.call_args.kwargs["text"])

    def test_skipping_after_failure_keeps_its_uncertain_result_visible(self):
        self.view.go = Mock()
        self.view.wake_failure = "Wake setup incomplete for USB 1-9. Rollback needs recovery."
        self.view.skip_usb_wake()
        text = self.view.wake_summary.configure.call_args.kwargs["text"]
        self.assertIn("no further changes", text)
        self.assertIn("has not verified", text)
        self.assertIn("Rollback needs recovery", text)
        self.view.show_test_summary()
        self.view.outcomes.refresh.assert_called_once_with()
        self.view.wake.enable_setup.assert_not_called()

    def test_customize_entry_rechecks_exact_port_and_identity_without_applying(self):
        requested = {**device("1-12.3"), "kind": "usb"}
        self.view.go = Mock()
        with patch.object(self.module, "command", return_value=[device(), requested]) as command, \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.start_with_device("1-12.3", requested["id"])
        command.assert_called_once_with("devices", "--all", "--json", as_json=True)
        self.view.go.assert_called_once_with(0, check=False)
        self.assertEqual(self.view.device_table.selection(), ("1-12.3",))
        self.assertEqual(self.view.target["port"], "1-12.3")
        self.view.wake.enable_setup.assert_not_called()

    def test_missing_customize_entry_never_falls_back_to_another_device(self):
        for observed in ([device("1-10")], [{**device(), "id": "045e:02ea"}]):
            with self.subTest(observed=observed):
                self.select(device("1-10"))
                self.view.go = Mock()
                with patch.object(self.module, "command", return_value=observed), \
                        patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
                    self.view.start_with_device("1-9", "2dc8:2031")
                self.assertEqual(self.view.device_table.selection(), ())
                self.assertIsNone(self.view.target)
                self.assertFalse(self.view.target_connected)
                self.view.wake.enable_setup.assert_not_called()
                self.assertIn("no longer on that USB port", self.view.device_status.configure.call_args.kwargs["text"])

    def test_bluetooth_wake_keeps_original_controller_and_never_selects_radio_row(self):
        adapter = {**device("1-8"), "kind": "bluetooth", "id": "8087:0026"}
        controller = {"name": "Living room controller", "address": "AA:BB:CC:DD:EE:FF", "adapter": "hci1",
                      "usb_port": "1-8", "usb_id": "8087:0026"}
        row = "bluetooth:hci1:AA:BB:CC:DD:EE:FF"
        with patch.object(self.module, "command", return_value=[adapter]), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[controller]):
            self.view.scan_devices()
        self.view.device_table.selection.return_value = (row,)
        self.view.select_device()
        ready = {**configured("1-8"), "kind": "bluetooth", "id": "8087:0026"}
        ready["wake_policy"]["managed_identity"] = "8087:0026"
        with self.flow([ready]), patch.object(self.module.bluetooth, "connected_controllers", return_value=[controller]):
            self.view.forward()
        self.assertEqual(self.view.device_table.selection(), (row,))
        self.assertEqual(self.view.target["key"], row)
        self.assertEqual(self.view.target["kind"], "bluetooth-controller")
        self.assertEqual(self.view.target["port"], "1-8")
        self.assertEqual(self.view.target["id"], "8087:0026")
        self.assertEqual(self.view.target["name"], "Living room controller")

    def test_changed_controller_on_shared_radio_resets_pending_plan_and_observations(self):
        adapter = {**device("1-8"), "kind": "bluetooth", "id": "8087:0026"}
        self.view.devices = {"1-8": adapter}
        for key, name in (("first", "First controller"), ("second", "Second controller")):
            self.view.devices[key] = dict(kind="bluetooth-controller", name=name, adapter="hci1",
                                          usb_port="1-8", usb_id="8087:0026")
        self.view.device_table.selection.return_value = ("first",)
        self.view.select_device()
        self.view.plan = Mock()
        self.view.outcomes.reset.reset_mock()
        self.view.device_table.selection.return_value = ("second",)
        self.view.select_device()
        self.assertIsNone(self.view.plan)
        self.view.outcomes.reset.assert_called_once_with(self.view.target)
        self.assertEqual(self.view.target["key"], "second")

    def test_same_read_preserves_results_but_saved_wake_changes_invalidate_them(self):
        selected = configured()
        self.select(selected)
        self.view.plan = Mock()
        self.view.outcomes.reset.reset_mock()
        with patch.object(self.module, "command", return_value=[selected]), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.scan_devices()
        self.assertIsNotNone(self.view.plan)
        self.view.outcomes.reset.assert_not_called()
        with patch.object(self.module, "command", return_value=[device()]), \
                patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
            self.view.scan_devices()
        self.assertIsNone(self.view.plan)
        self.view.outcomes.reset.assert_called_once_with(self.view.target)

    def test_changed_hub_or_missing_device_preserves_identity_but_blocks_actions(self):
        selected = device(parents=[hub()])
        self.select(selected)
        original = dict(self.view.target)
        for observed in ([device(parents=[hub("1-7")])], []):
            with self.subTest(observed=observed):
                self.view.target_connected = True
                self.view.outcomes.reset.reset_mock()
                with patch.object(self.module, "command", return_value=observed), \
                        patch.object(self.module.bluetooth, "connected_controllers", return_value=[]):
                    self.view.scan_devices()
                self.assertEqual(self.view.target, original)
                self.assertFalse(self.view.target_connected)
                self.assertEqual(self.view.device_table.selection(), ())
                self.view.outcomes.reset.assert_called_once_with(original)
                self.view.next.state.assert_called_with(["disabled"])

    def test_reapplying_wake_clears_old_observations_before_request(self):
        self.select(configured())
        self.view.outcomes.reset.reset_mock()
        self.view.go = Mock()
        self.view.forward()
        self.view.outcomes.reset.assert_called_once_with(self.view.target)
        self.view.wake.enable_setup.assert_called_once()
