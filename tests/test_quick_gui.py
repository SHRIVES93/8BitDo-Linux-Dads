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
        for key in ("app", "choice", "report", "submit", "hint", "skip", "portrait", "welcome", "play",
                    "progress", "back", "next", "device_table", "skip_wake", "device_retry", "other_usb"):
            setattr(self.view, key, Mock())
        self.view.step = 2
        self.view.finished = False
        self.view.devices = {}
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
        self.view.ports = ["1-11.2", "1-12"]
        self.view.choice.current.return_value = 1

    def test_selected_port_and_no_writes_when_blocked(self):
        plan = quicksetup.Plan(blockers=["Turn on the controller"])
        with patch.object(quicksetup, "check", return_value=plan) as check, \
                patch.object(quicksetup, "apply") as apply:
            self.view.check()
            check.assert_called_once_with("1-12")
            self.view.apply()
            self.view.submit.state.assert_called_with(["disabled"])
            apply.assert_not_called()

    def test_approval_applies_once_and_updates_settings_view(self):
        plan = quicksetup.Plan(actions=["Keep existing Steam hook"], changes={"OPEN_STEAM_BIG_PICTURE": "0"})
        saved = {**self.view.app.loaded_settings, **plan.changes}
        with patch.object(quicksetup, "apply", return_value=quicksetup.Plan()) as apply, \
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

    def test_setup_refreshes_revision_without_losing_unrelated_unsaved_fields(self):
        plan = quicksetup.Plan(actions=["Keep existing Steam hook"], changes={"OPEN_STEAM_BIG_PICTURE": "0"})
        self.view.app.values["RESUME_DELAY"].get.return_value = "27"
        saved = {**self.view.app.loaded_settings, **plan.changes, "START_STEAM": "1"}
        with patch.object(quicksetup, "apply", return_value=quicksetup.Plan()), \
                patch.object(quicksetup.config, "snapshot", return_value=(saved, "after-setup")):
            self.view.show(plan)
            self.view.apply()
        self.assertEqual(self.view.app.settings_revision, "after-setup")
        self.assertEqual(self.view.app.loaded_settings, saved)
        self.assertEqual(self.view.app.values["RESUME_DELAY"].get(), "27")
        self.assertEqual(self.view.app.values["START_STEAM"].get(), "1")
        self.assertEqual(self.view.app.values["OPEN_STEAM_BIG_PICTURE"].get(), "0")

    def test_cancel_requires_new_check(self):
        plan = quicksetup.Plan(actions=["Install KScreen"])
        with patch.object(quicksetup, "apply", side_effect=RuntimeError("Cancelled")) as apply:
            self.view.show(plan)
            self.view.apply()
            self.view.apply()
            apply.assert_called_once()
            self.view.submit.state.assert_called_with(["disabled"])
            self.view.report.insert.assert_called_with("1.0", "Cancelled")
