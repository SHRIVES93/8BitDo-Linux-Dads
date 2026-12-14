"""History preserves explicit observations and invalidates only relevant context."""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src.button_buddy import config, reconnect, verification


class VerificationTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(config, "CONFIG", self.root / "config"))
        stack.enter_context(patch.object(reconnect, "DIRECTORY", self.root / "units"))
        self.settings = config._read(config.EXAMPLE)
        stack.enter_context(patch.object(config, "load", side_effect=lambda: self.settings.copy()))
        self.target = {"key": "1-2", "id": "2dc8:2031", "kind": "receiver", "port": "1-2", "name": "Private name"}

    def test_explicit_results_survive_reload_and_keep_failed_history(self):
        first = verification.record(self.target, "wake", "no")
        verification.record(self.target, "wake", "yes")
        self.assertEqual([item["answer"] for item in verification.history(self.target)], ["no", "yes"])
        self.assertEqual(verification.latest(self.target)["wake"]["answer"], "yes")
        self.assertFalse(verification.latest(self.target)["wake"]["stale"])
        self.assertIn("+00:00", first["date"])
        self.assertEqual(verification._path().stat().st_mode & 0o777, 0o600)
        self.assertNotIn("Private name", verification._path().read_text())

    def test_identical_devices_and_cosmetic_changes_do_not_share_or_invalidate_answers(self):
        verification.record(self.target, "input", "yes")
        other = {**self.target, "key": "1-3", "port": "1-3"}
        self.assertEqual(verification.history(other), [])
        renamed = {**self.target, "name": "Blue", "color": "cyan"}
        self.assertFalse(verification.latest(renamed)["input"]["stale"])

    def test_relevant_setting_change_marks_only_affected_checks_stale(self):
        verification.record(self.target, "input", "yes")
        verification.record(self.target, "wake", "yes")
        self.settings["START_STEAM"] = "1" if self.settings["START_STEAM"] == "0" else "0"
        result = verification.latest(self.target)
        self.assertTrue(result["input"]["stale"])
        self.assertFalse(result["wake"]["stale"])
        self.assertEqual(len(verification.history(self.target)), 2)

    def test_new_trial_untested_answer_does_not_resurrect_old_success(self):
        verification.record(self.target, "picture", "yes")
        verification.record(self.target, "picture", "skip")
        self.assertEqual(verification.latest(self.target)["picture"]["answer"], "skip")

    def test_future_and_malformed_history_are_preserved(self):
        for raw in ('{"schema":2,"observations":[]}', '{broken'):
            verification._path().write_text(raw)
            with self.assertRaises(ValueError):
                verification.record(self.target, "input", "yes")
            self.assertEqual(verification._path().read_text(), raw)

    def test_support_export_excludes_other_devices_and_local_identity(self):
        from src.button_buddy import doctor
        verification.record(self.target, "wake", "no")
        second = {**self.target, "key": "1-3", "port": "1-3"}
        verification.record(second, "wake", "yes")
        with patch.object(doctor, "report", return_value={"usb": [
                {"id": "2dc8:2031", "port": "1-2"}, {"id": "2dc8:2031", "port": "1-3"}]}):
            report = verification.support_report(self.target)
        self.assertEqual(report["diagnostics"]["usb"], [{"id": "2dc8:2031", "port": "1-2"}])
        self.assertEqual(len(report["observations"]), 1)
        self.assertNotIn("device", report["observations"][0])
        self.assertNotIn("Private name", json.dumps(report))
