"""Exercise desktop setup callbacks without requiring a running display server."""
import unittest
from unittest.mock import Mock, patch

from src.button_buddy import quicksetup


class QuickCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui.quick_setup import QuickSetup
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        self.view = QuickSetup.__new__(QuickSetup)
        for key in ("app", "report", "submit", "hint", "skip", "portrait", "welcome", "play", "outcomes",
                    "progress", "back", "next", "device_table", "skip_wake", "device_retry", "other_usb",
                    "retry", "change_device", "tv_device"):
            setattr(self.view, key, Mock())
        self.view.step = 2
        self.view.finished = False
        self.view.devices = {}
        self.view.target = dict(key="1-12", kind="receiver", name="Chosen receiver", port="1-12",
                                id="2dc8:2031", adapter="", hubs=())
        self.view.target_connected = True
        self.view.observed_tv = None
        self.view.plan = None
        self.view.go = Mock()
        self.view.app.busy = False
        self.view.app.poses = dict.fromkeys(("coffee", "inspect", "setup", "ready"))
        self.view.app.run.side_effect = lambda label, work, done: done(work())
        self.view.app.loaded_settings = quicksetup.config._read(quicksetup.config.EXAMPLE)
        self.view.app.settings_revision = "before-setup"
        self.view.app.values = {}
        for key, text in self.view.app.loaded_settings.items():
            value = Mock()
            value.get.return_value = text
            value.set.side_effect = lambda text, field=value: setattr(field.get, "return_value", text)
            self.view.app.values[key] = value

        def set_settings(values, revision):
            self.view.app.loaded_settings = values.copy()
            self.view.app.settings_revision = revision
            for key, text in values.items():
                self.view.app.values[key].set(text)

        self.view.app.set_settings.side_effect = set_settings

    def plan(self, **fields):
        return quicksetup.Plan(port=self.view.target["port"], identity=self.view.target["id"], **fields)

    def test_selected_port_and_no_writes_when_blocked(self):
        plan = quicksetup.Plan(blockers=["Turn on the controller"])
        with patch.object(quicksetup, "check", return_value=plan) as check, \
                patch.object(quicksetup, "apply") as apply:
            self.view.check()
            check.assert_called_once_with("1-12", expected_id="2dc8:2031")
            self.view.apply()
            self.view.submit.state.assert_called_with(["disabled"])
            apply.assert_not_called()

    def test_approval_applies_once_and_updates_settings_view(self):
        plan = self.plan(actions=["Keep existing Steam hook"], changes={"OPEN_STEAM_BIG_PICTURE": "0"})
        saved = {**self.view.app.loaded_settings, **plan.changes}
        with patch.object(quicksetup, "apply", return_value=self.plan()) as apply, \
                patch.object(quicksetup.config, "snapshot", return_value=(saved, "after-setup")):
            self.view.show(plan)
            self.view.submit.state.assert_called_with(["!disabled"])
            apply.assert_not_called()
            self.view.apply()
            self.view.apply()
            apply.assert_called_once_with(plan)
            self.view.app.values["OPEN_STEAM_BIG_PICTURE"].set.assert_called_once_with("0")
            self.assertEqual(self.view.app.settings_revision, "after-setup")
            self.assertEqual(self.view.app.loaded_settings, saved)
            self.view.go.assert_called_once_with(3, check=False)
            self.view.outcomes.reset.assert_called_with(self.view.target)

    def test_setup_refreshes_revision_without_losing_unrelated_unsaved_fields(self):
        plan = self.plan(actions=["Keep existing Steam hook"], changes={"OPEN_STEAM_BIG_PICTURE": "0"})
        self.view.app.values["RESUME_DELAY"].get.return_value = "27"
        saved = {**self.view.app.loaded_settings, **plan.changes, "START_STEAM": "1"}
        with patch.object(quicksetup, "apply", return_value=self.plan()), \
                patch.object(quicksetup.config, "snapshot", return_value=(saved, "after-setup")):
            self.view.show(plan)
            self.view.apply()
        self.assertEqual(self.view.app.settings_revision, "after-setup")
        self.assertEqual(self.view.app.loaded_settings, saved)
        self.assertEqual(self.view.app.values["RESUME_DELAY"].get(), "27")
        self.assertEqual(self.view.app.values["START_STEAM"].get(), "1")
        self.assertEqual(self.view.app.values["OPEN_STEAM_BIG_PICTURE"].get(), "0")

    def test_cancel_requires_new_check(self):
        plan = self.plan(actions=["Install KScreen"])
        with patch.object(quicksetup, "apply", side_effect=RuntimeError("Cancelled")) as apply:
            self.view.show(plan)
            self.view.apply()
            self.view.apply()
            apply.assert_called_once()
            self.view.submit.state.assert_called_with(["disabled"])
            self.view.report.insert.assert_called_with("1.0", "Cancelled")

    def test_one_selected_context_is_used_even_when_another_receiver_is_available(self):
        plan = self.plan(choices=(("1-9", "2dc8:3109"), ("1-12", "2dc8:2031")), actions=["Enable TV trigger"])
        with patch.object(quicksetup, "check", return_value=plan) as check:
            self.view.check_tv()
        check.assert_called_once_with("1-12", expected_id="2dc8:2031")
        self.assertIn("Chosen receiver", self.view.tv_device.configure.call_args.kwargs["text"])
        self.assertIn("1-12", self.view.tv_device.configure.call_args.kwargs["text"])

    def test_unsupported_or_absent_selection_never_checks_an_unrelated_8bitdo_receiver(self):
        targets = (None, {**self.view.target, "kind": "bluetooth-controller"},
                   {**self.view.target, "kind": "bluetooth"}, {**self.view.target, "id": "045e:02ea"})
        for target in targets:
            with self.subTest(target=target), patch.object(quicksetup, "check") as check, \
                    patch.object(quicksetup, "apply") as apply:
                self.view.target = target
                self.view.check_tv()
                self.view.apply()
                check.assert_not_called()
                apply.assert_not_called()
                self.assertIsNone(self.view.plan)
                self.view.submit.state.assert_called_with(["disabled"])

    def test_missing_original_device_keeps_its_context_without_applying(self):
        self.view.target_connected = False
        with patch.object(quicksetup, "check") as check:
            self.view.check_tv()
        check.assert_not_called()
        self.assertIn("Chosen receiver", self.view.tv_device.configure.call_args.kwargs["text"])
        self.assertIn("no longer available", self.view.report.insert.call_args.args[1])

    def test_mismatched_backend_plan_and_later_selection_change_cannot_apply(self):
        wrong = quicksetup.Plan(port="1-9", identity="2dc8:3109", actions=["Enable TV trigger"])
        with patch.object(quicksetup, "apply") as apply:
            self.view.show(wrong)
            self.view.apply()
            apply.assert_not_called()
            self.assertIsNone(self.view.plan)
            self.view.show(self.plan(actions=["Enable TV trigger"]))
            self.view.target = {**self.view.target, "port": "1-15"}
            self.view.apply()
            apply.assert_not_called()

    def test_stale_worker_result_is_discarded_without_retargeting(self):
        original = self.plan(actions=["Enable TV trigger"])
        self.view.app.run.side_effect = None
        with patch.object(quicksetup, "check", return_value=original):
            self.view.check_tv()
            _, work, done = self.view.app.run.call_args.args
            result = work()
            self.view.target = {**self.view.target, "key": "1-15", "port": "1-15"}
            done(result)
        self.assertIsNone(self.view.plan)
        self.view.submit.state.assert_called_with(["disabled"])
        self.assertIn("selected device changed", self.view.hint.configure.call_args.kwargs["text"])

    def test_same_check_preserves_answers_but_changed_tv_configuration_resets_them(self):
        self.view.show(self.plan())
        self.view.outcomes.reset.reset_mock()
        self.view.show(self.plan())
        self.view.outcomes.reset.assert_not_called()
        self.view.show(self.plan(actions=["Restart stopped TV trigger"]))
        self.view.outcomes.reset.assert_called_once_with(self.view.target)

    def test_launch_reports_only_that_request_started_and_respects_busy_state(self):
        self.view.app.busy = True
        self.assertFalse(self.view.launch())
        self.view.app.run.assert_not_called()
        self.view.app.busy = False
        with patch("src.button_buddy.gui.quick_setup.command") as command:
            self.assertTrue(self.view.launch())
        command.assert_called_once_with("play")
