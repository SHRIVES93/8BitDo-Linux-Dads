"""Per-device wake controls preserve identity, policy intent and failure details."""
import subprocess
import unittest
from unittest.mock import Mock, patch


def device(port="1-9", state="disabled", **policy):
    return {"port": port, "id": "2dc8:2031", "name": "Controller receiver", "kind": "receiver",
            "wakeup": state, "gamepads": ["/dev/input/event1"], "parents": [],
            "wake_policy": {"state": state, "saved_state": None, "managed": False,
                            "persistent": False, "manageable": state in ("enabled", "disabled"),
                            "parents": [], "reason": "", "managed_identity": None,
                            "include_parents": False, **policy}}


def configured(port="1-9", **policy):
    return device(port, "enabled", managed=True, saved_state="enabled", persistent=True,
                  managed_identity="2dc8:2031", **policy)


def hub(port="1-8", state="disabled", **values):
    return {"kind": "hub", "port": port, "id": "05e3:0608", "wakeup": state,
            "editable": True, "managed_by": [], **values}


class WakeCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui import usb_wake
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.module = usb_wake
        self.view = usb_wake.WakeControls.__new__(usb_wake.WakeControls)
        for name in ("app", "refresh", "heading", "details", "result", "toggle", "save", "restore",
                     "remember_box", "parents_box", "remember", "parents", "restore_row", "power_on"):
            setattr(self.view, name, Mock())
        self.view.guided = False
        self.view.device = None
        self.view.app.busy = False
        self.view.app.run.side_effect = lambda label, work, done: done(work())
        for value in (self.view.remember, self.view.parents):
            value.set.side_effect = lambda text, field=value: setattr(field.get, "return_value", text)

    def test_one_click_sets_exact_port_identity_with_graphical_authorization(self):
        self.view.show(device("1-9.2"))
        self.view.parents.set("1")
        with patch.object(self.module, "command") as command:
            self.view.change()
        command.assert_called_once_with("wake", "1-9.2", "--state", "enabled", "--id", "2dc8:2031",
                                        "--graphical", "--apply", "--persist", "--parents")
        self.assertEqual(self.view.device["wakeup"], "disabled")
        self.assertIn("Test physical wake separately", self.view.refresh.call_args.args[0])

    def test_off_is_explicit_and_does_not_disable_shared_hubs_directly(self):
        self.view.show(device(state="enabled", managed=True, persistent=True, saved_state="enabled"))
        self.view.parents.set("1")
        with patch.object(self.module, "command") as command:
            self.view.change()
        command.assert_called_once_with("wake", "1-9", "--state", "disabled", "--id", "2dc8:2031",
                                        "--graphical", "--apply", "--persist")

    def test_current_on_choice_can_be_saved_without_toggling_off_first(self):
        self.view.show(device(state="enabled"))
        self.view.parents.set("1")
        with patch.object(self.module, "command") as command:
            self.view.save_choice()
        self.assertEqual(command.call_args.args[3], "enabled")
        self.assertIn("--persist", command.call_args.args)
        self.assertIn("--parents", command.call_args.args)

    def test_temporary_policy_and_undo_keep_original_identity(self):
        self.view.show(device(managed=True, persistent=False, saved_state="disabled"))
        self.assertEqual(self.view.remember.get(), "0")
        with patch.object(self.module, "command") as command:
            self.view.change()
            self.assertNotIn("--persist", command.call_args.args)
            command.reset_mock()
            self.view.undo()
        command.assert_called_once_with("wake", "1-9", "--undo", "--id", "2dc8:2031", "--graphical", "--apply")

    def test_cancel_and_partial_failure_refresh_observed_state_without_success_claim(self):
        self.view.show(device())
        with patch.object(self.module, "command", side_effect=RuntimeError("Authorization cancelled")):
            self.view.change()
        self.view.refresh.assert_called_once_with("USB 1-9: Authorization cancelled")
        self.assertEqual(self.view.device["wakeup"], "disabled")
        self.assertNotIn("set to on", self.view.result.configure.call_args.kwargs["text"])

    def test_unknown_or_readonly_states_are_never_presented_as_off(self):
        for state in ("unsupported", "unavailable", "unreadable"):
            with self.subTest(state=state), patch.object(self.module, "command") as command:
                self.view.show(device(state=state))
                self.view.change()
                self.view.save_choice()
                self.view.toggle.state.assert_called_with(["disabled"])
                command.assert_not_called()
                self.assertNotIn("USB wake off", self.view.heading.configure.call_args.kwargs["text"])
        with patch.object(self.module, "command") as command:
            self.view.show(device(manageable=False, reason="Saved record changed"))
            self.view.change()
            command.assert_not_called()

    def test_busy_or_lost_selection_cannot_repeat_a_write(self):
        self.view.show(device())
        self.view.app.busy = True
        with patch.object(self.module, "command") as command:
            self.view.change()
            self.view.show(None)
            self.view.undo()
            command.assert_not_called()

    def test_root_and_shared_hub_status_remain_visible(self):
        data = device()
        data["wake_policy"]["parents"] = [
            {"kind": "hub", "port": "1-9", "wakeup": "enabled", "editable": True, "managed_by": ["1-9.3"]},
            {"kind": "root", "port": "usb1", "wakeup": "disabled", "editable": False}]
        self.view.show(data)
        text = self.view.details.configure.call_args.kwargs["text"]
        self.assertIn("shared with 1-9.3", text)
        self.assertIn("Root usb1: Off (observe only)", text)

    def test_existing_saved_hub_scope_survives_a_persistence_only_change(self):
        self.view.show(device(state="enabled", managed=True, persistent=True, saved_state="enabled", include_parents=True))
        self.assertEqual(self.view.parents.get(), "1")
        self.view.remember.set("0")
        with patch.object(self.module, "command") as command:
            self.view.save_choice()
        self.assertIn("--parents", command.call_args.args)
        self.assertNotIn("--persist", command.call_args.args)

    def test_completion_identifies_original_device_when_selection_changes(self):
        self.view.show(device("1-9.2"))
        pending = []
        self.view.app.run.side_effect = lambda label, work, done: pending.extend((work, done))
        self.view.change()
        self.view.show(device("1-9.3"))
        with patch.object(self.module, "command"):
            pending[1](pending[0]())
        text = self.view.refresh.call_args.args[0]
        self.assertIn("1-9.2", text)
        self.assertNotIn("1-9.3", text)

    def test_interrupted_transaction_keeps_restore_available_but_blocks_new_choices(self):
        self.view.show(device(managed=True, manageable=False, reason="Restore the interrupted wake change first."))
        self.view.toggle.state.assert_called_with(["disabled"])
        self.view.restore.state.assert_called_with(["!disabled"])
        with patch.object(self.module, "command") as command:
            self.view.change()
            command.assert_not_called()
            self.view.undo()
            self.assertIn("--undo", command.call_args.args)

    def test_replaced_device_restore_uses_saved_policy_identity(self):
        self.view.show(device(managed=True, manageable=False, managed_identity="045e:02ea",
                              reason="Saved policy belongs to a different device. Restore it first."))
        self.assertIn("045e:02ea", self.view.details.configure.call_args.kwargs["text"])
        with patch.object(self.module, "command") as command:
            self.view.undo()
        command.assert_called_once_with("wake", "1-9", "--undo", "--id", "045e:02ea", "--graphical", "--apply")
        self.assertIn("saved policy 045e:02ea", self.view.refresh.call_args.args[0])

    def test_guided_action_enables_and_saves_the_adapter_and_external_hubs(self):
        self.view.guided = True
        selected = device("1-8.2", parents=[hub(), hub("usb1", kind="root", editable=False)])
        self.view.show(selected)
        self.assertIn("USB wake is off", self.view.heading.configure.call_args.kwargs["text"])
        self.assertIn("restarts", self.view.details.configure.call_args.kwargs["text"])
        self.assertIn("1-8", self.view.details.configure.call_args.kwargs["text"])
        self.assertNotIn("Root usb1: Off", self.view.details.configure.call_args.kwargs["text"])
        self.view.remember.set("0")
        self.view.parents.set("0")
        completed = Mock()
        with patch.object(self.module, "command") as command:
            self.assertTrue(self.view.enable_setup(completed))
        command.assert_called_once_with("wake", "1-8.2", "--state", "enabled", "--id", "2dc8:2031",
                                        "--graphical", "--apply", "--persist", "--parents")
        self.assertIsNone(completed.call_args.args[0])
        self.assertIn("Checking saved USB wake", completed.call_args.args[1])
        self.view.refresh.assert_not_called()

    def test_guided_action_saves_an_already_enabled_adapter_and_never_toggles_off(self):
        self.view.guided = True
        self.view.show(device(state="enabled"))
        with patch.object(self.module, "command") as command:
            self.view.enable_setup(Mock())
        command.assert_called_once_with("wake", "1-9", "--state", "enabled", "--id", "2dc8:2031",
                                        "--graphical", "--apply", "--persist")

    def test_guided_recovery_preserves_inline_restore_and_original_identity(self):
        self.view.guided = True
        self.view.show(device(managed=True, manageable=False, managed_identity="045e:02ea",
                              reason="Saved policy belongs to a different device. Restore it first."))
        self.view.restore_row.pack.assert_called_once()
        self.assertIn("Restore previous settings", self.view.details.configure.call_args.kwargs["text"])
        with patch.object(self.module, "command") as command:
            self.assertFalse(self.view.enable_setup(Mock()))
            command.assert_not_called()
            self.view.undo()
        self.assertEqual(command.call_args.args[4], "045e:02ea")

    def test_guided_unavailable_adapter_explains_connection_and_skip_choices(self):
        self.view.guided = True
        self.view.show(device(state="unavailable"))
        self.assertIn("Skip USB wake", self.view.details.configure.call_args.kwargs["text"])
        with patch.object(self.module, "command") as command:
            self.assertFalse(self.view.enable_setup(Mock()))
        command.assert_not_called()


class SetupVerificationTests(unittest.TestCase):
    def test_on_saved_for_matching_device_and_hubs_is_required(self):
        from src.button_buddy.gui.usb_wake import setup_problem, setup_target

        target = setup_target(device("1-8.2", parents=[hub()]))
        ready = configured("1-8.2", include_parents=True,
                           parents=[hub(state="enabled"), hub("usb1", kind="root", editable=False)])
        self.assertEqual(setup_problem([ready], target), "")
        for changes in ({"saved_state": "disabled"}, {"persistent": False}, {"managed": False},
                        {"managed_identity": "045e:02ea"}, {"include_parents": False},
                        {"parents": [hub(state="disabled")]}, {"parents": [hub("1-7", state="enabled")]},
                        {"reason": "An interrupted wake change needs recovery.", "manageable": False}):
            with self.subTest(changes=changes):
                observed = {**ready, "wake_policy": {**ready["wake_policy"], **changes}}
                self.assertTrue(setup_problem([observed], target))

    def test_unplug_replacement_and_failed_read_never_claim_ready(self):
        from src.button_buddy.gui.usb_wake import setup_problem, setup_target

        target = setup_target(device())
        self.assertIn("no longer connected", setup_problem([], target))
        self.assertIn("could not be read", setup_problem(None, target))
        self.assertIn("different device", setup_problem([{**configured(), "id": "045e:02ea"}], target))
        self.assertIn("still off", setup_problem([device()], target))


class CommandTimeoutTests(unittest.TestCase):
    def test_graphical_transaction_waits_for_authorization_and_completion(self):
        from src.button_buddy.gui import commands

        result = subprocess.CompletedProcess([], 0, "changed", "")
        with patch.object(commands.subprocess, "run", return_value=result) as run:
            commands.command("wake", "1-9", "--graphical", "--apply")
            self.assertIsNone(run.call_args.kwargs["timeout"])
            commands.command("devices", "--json")
            self.assertEqual(run.call_args.kwargs["timeout"], 135)
