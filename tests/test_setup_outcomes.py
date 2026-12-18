"""Setup answers describe observations, never command status or another device."""
import unittest
from concurrent.futures import Future
from unittest.mock import Mock, patch


class OutcomeCallbacks(unittest.TestCase):
    def setUp(self):
        try:
            from src.button_buddy.gui.setup_outcomes import CHECKS, SetupOutcomes
        except ImportError as exc:
            if exc.name in ("tkinter", "_tkinter"):
                self.skipTest("Tk unavailable")
            raise
        from src.button_buddy import verification
        latest = patch.object(verification, "latest", return_value={})
        record = patch.object(verification, "record_many", side_effect=lambda _target, answers: [
            {"check": key, "answer": value, "date": "2026-12-14T00:00:00+00:00", "context": {"complete": True}}
            for key, value in answers.items()])
        self.addCleanup(latest.stop)
        self.addCleanup(record.stop)
        self.latest = latest.start()
        self.record = record.start()
        self.keys = tuple(key for key, *_ in CHECKS)
        self.view = SetupOutcomes.__new__(SetupOutcomes)
        for name in ("quick", "context", "progress", "question", "instructions", "feedback", "summary",
                     "play", "refresh_button", "suspend_button", "yes", "no", "untested", "previous", "next", "pane", "export_button"):
            setattr(self.view, name, Mock())
        self.view.app = self.view.quick.app
        self.view.app.busy = False
        self.view.quick.plan = None
        self.view.quick.wake_failure = ""
        self.view._poll = None
        self.view._history_poll = None
        self.view._history_job = None
        self.view._history_mutation = False
        self.view._generation = 0
        self.view._unsaved = set()
        def submit(work):
            result = Future()
            try:
                result.set_result(work())
            except Exception as exc:
                result.set_exception(exc)
            return result
        self.view.app.worker.submit.side_effect = submit
        self.target = {"key": "1-11.2", "name": "Selected controller", "kind": "receiver",
                       "port": "1-11.2", "id": "2dc8:2031"}
        self.view.quick.target = self.target
        self.view.quick.target_connected = True
        self.view.reset(self.target)

    def test_redraw_does_not_probe_and_entry_rechecks_cached_success(self):
        self.view.answer("yes")
        self.latest.reset_mock()
        self.view.refresh()
        self.view.refresh()
        self.latest.assert_not_called()
        self.latest.return_value = {"input": {"date": "2026-12-14T00:00:00+00:00", "answer": "yes", "stale": True}}
        self.view._shown(Mock(widget=self.view.pane))
        self.latest.assert_called_once_with(self.target)
        self.assertIsNone(self.view.answers["input"])
        self.assertIn("could not be verified", self.text("feedback"))

    def test_context_probe_runs_on_worker_and_does_not_block_or_adopt_an_old_target(self):
        pending = Future()
        pending.set_running_or_notify_cancel()
        self.view.app.worker.submit.side_effect = lambda _work: pending
        self.latest.reset_mock()
        self.view.recheck()
        self.latest.assert_not_called()
        self.view.yes.state.assert_called_with(["disabled"])
        self.view.export_button.state.assert_called_with(["disabled"])
        finish = self.view.app.root.after.call_args.args[1]
        self.view.app.worker = None
        self.view.reset({**self.target, "key": "1-12", "port": "1-12"})
        pending.set_result({"input": {"date": "2026-12-14T00:00:00+00:00", "answer": "yes", "stale": False}})
        finish()
        self.assertEqual(self.view.target["port"], "1-12")
        self.assertFalse(any(self.view.answers.values()))

    def test_changing_selection_does_not_cancel_an_accepted_answer_write(self):
        pending = Future()
        self.view.app.worker.submit.side_effect = lambda _work: pending
        self.view.answer("yes")
        work = self.view.app.worker.submit.call_args.args[0]
        finish = self.view.app.root.after.call_args.args[1]
        self.view.app.worker = None
        self.view.reset({**self.target, "key": "1-12", "port": "1-12"})
        self.assertFalse(pending.cancelled())
        pending.set_result(work())
        finish()
        self.record.assert_called_once_with(self.target, {"input": "yes"})
        self.assertFalse(any(self.view.answers.values()))

    def test_new_trial_records_one_atomic_batch_without_creating_passes(self):
        self.view.app.try_suspend.return_value = True
        self.view.run_action("suspend")
        self.record.assert_called_once_with(self.target, {"wake": "skip", "picture": "skip", "audio": "skip"})
        self.assertTrue(all(self.view.answers[key] is None for key in ("wake", "picture", "audio")))

    def test_export_control_disables_when_busy_or_without_a_selection(self):
        self.view.export_button.state.assert_called_with(["!disabled"])
        self.view.app.busy = True
        self.view.refresh()
        self.view.export_button.state.assert_called_with(["disabled"])
        self.view.app.busy = False
        self.view.reset(None)
        self.view.export_button.state.assert_called_with(["disabled"])

    def test_passive_widgets_have_no_host_probes_or_history_writes(self):
        self.view.app.worker = None
        self.latest.reset_mock()
        self.record.reset_mock()
        self.view.reset(self.target)
        self.view.answer("yes")
        self.latest.assert_not_called()
        self.record.assert_not_called()
        self.assertIn("not saved", self.view.storage_notice)

    def text(self, label):
        return getattr(self.view, label).configure.call_args.kwargs["text"]

    def test_finish_without_answers_does_not_run_actions_or_claim_passes(self):
        self.view.finish()
        self.assertEqual(self.view.answers, dict.fromkeys(self.keys))
        self.assertEqual(self.text("summary").count("Not tested"), len(self.keys))
        self.assertNotIn("Worked", self.text("summary"))
        self.view.app.run.assert_not_called()
        self.view.quick.launch.assert_not_called()

    def test_answers_can_be_corrected_and_refresh_or_navigation_preserves_them(self):
        self.view.answer("yes")
        self.view.move(1)
        self.view.answer("no")
        self.assertIn("Steam Input mapping", self.text("feedback"))
        self.view.refresh()
        self.view.move(-1)
        self.view.answer("no")
        self.view.finish()
        self.assertEqual(self.view.answers["input"], "no")
        self.assertEqual(self.view.answers["trigger"], "no")
        self.assertIn("Controller input: Did not work", self.text("summary"))
        self.assertIn("TV trigger while awake: Did not work", self.text("summary"))

    def test_a_new_device_clears_previous_observations_and_finish_state(self):
        self.view.answer("yes")
        self.view.finish()
        second = {**self.target, "key": "1-12", "port": "1-12"}
        self.view.quick.target = second
        self.view.reset(second)
        self.assertEqual(self.view.answers, dict.fromkeys(self.keys))
        self.assertFalse(self.view.completed)
        self.assertIn("1-12", self.text("context"))
        second["name"] = "Changed caller data"
        self.assertEqual(self.view.target["name"], self.target["name"])

    def test_missing_selection_cannot_record_an_answer_or_request_suspend(self):
        self.view.reset(None)
        self.view.answer("yes")
        self.view.run_action("suspend")
        self.view.app.try_suspend.assert_not_called()
        self.assertFalse(any(self.view.answers.values()))
        self.view.yes.state.assert_called_with(["disabled"])

    def test_a_remembered_but_disconnected_or_replaced_target_is_not_testable(self):
        for current, connected in ((self.target, False), ({**self.target, "id": "2dc8:3109"}, True)):
            with self.subTest(current=current, connected=connected):
                self.view.quick.target = current
                self.view.quick.target_connected = connected
                self.view.reset(self.target)
                self.view.answer("yes")
                self.view.run_action("suspend")
                self.view.app.try_suspend.assert_not_called()
                self.assertFalse(any(self.view.answers.values()))
                self.view.yes.state.assert_called_with(["disabled"])
                self.assertIn("not currently available", self.text("context"))

    def test_cancelled_confirmation_keeps_prior_observations(self):
        self.view.answers.update(dict.fromkeys(self.keys, "yes"))
        self.view.app.try_suspend.return_value = False
        self.view.run_action("suspend")
        self.assertEqual(self.view.answers, dict.fromkeys(self.keys, "yes"))
        self.view.app.root.after.assert_not_called()

    def test_starting_a_trial_clears_only_relevant_observations_and_never_passes(self):
        for action, cleared in (("input", ("input",)), ("display", ("trigger", "picture", "audio")),
                                ("suspend", ("wake", "picture", "audio"))):
            with self.subTest(action=action):
                self.view.answers.update(dict.fromkeys(self.keys, "yes"))
                self.view.quick.launch.return_value = True
                self.view.app.test_refresh.return_value = True
                self.view.app.try_suspend.return_value = True
                self.view.run_action(action)
                self.assertEqual(self.view.answers, {key: None if key in cleared else "yes" for key in self.keys})
                # Ending the operation has no success signal for physical results.
                self.view._watch_action()
                self.assertTrue(all(self.view.answers[key] is None for key in cleared))

    def test_pending_action_locks_answers_and_second_action_then_unlocks(self):
        def request():
            self.view.app.busy = True
            return True

        self.view.app.try_suspend.side_effect = request
        self.view.app.root.after.return_value = "pending"
        self.view.run_action("suspend")
        self.view.yes.state.assert_called_with(["disabled"])
        self.view.answer("yes")
        self.view.move(1)
        self.view.run_action("suspend")
        self.view.app.try_suspend.assert_called_once()
        self.assertFalse(any(self.view.answers.values()))
        self.assertEqual(self.view.index, 0)
        self.assertEqual(self.view._poll, "pending")
        self.view.app.busy = False
        self.view._watch_action()
        self.view.yes.state.assert_called_with(["!disabled"])
        self.assertIsNone(self.view._poll)

    def test_wake_answer_is_self_reported_and_fallback_has_explicit_guidance(self):
        self.view.move(self.keys.index("wake"))
        self.assertIn("turn the controller off before each test", self.text("instructions"))
        self.assertIn("With PC Bluetooth, stay connected until the PC sleeps", self.text("instructions"))
        self.assertIn("tap SYNC once", self.text("instructions"))
        self.assertIn("back on in the same mode", self.text("instructions"))
        self.assertIn("If you needed that fallback, answer No", self.text("instructions"))
        self.view.answer("yes")
        self.assertIn("does not identify the wake source", self.text("feedback"))
        self.view.answer("no")
        self.assertIn("BIOS/UEFI", self.text("feedback"))

    def test_direct_refresh_is_distinct_from_a_controller_trigger(self):
        self.view.move(self.keys.index("trigger"))
        self.assertIn("cannot confirm the controller trigger", self.text("instructions"))
        self.assertIn("has not been verified", self.text("instructions"))
        self.view.quick.plan = Mock(ready=True, instruction="Reconnect, then tap Xbox/Guide/Home once.")
        self.view.refresh()
        self.assertIn("Reconnect, then tap Xbox/Guide/Home once", self.text("instructions"))
        self.assertIsNone(self.view.answers["trigger"])

    def test_finish_keeps_uncertain_wake_setup_visible(self):
        self.view.quick.wake_failure = "Saved wake policy could not be confirmed."
        self.view.finish()
        self.assertIn(self.view.quick.wake_failure, self.text("summary"))

    def test_destroy_cancels_only_this_views_pending_update(self):
        self.view._poll = "pending"
        self.view._destroy(Mock(widget=self.view.question))
        self.view.app.root.after_cancel.assert_not_called()
        self.view._destroy(Mock(widget=self.view.pane))
        self.view.app.root.after_cancel.assert_called_once_with("pending")
        self.assertIsNone(self.view._poll)
