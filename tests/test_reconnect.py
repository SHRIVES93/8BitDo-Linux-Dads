"""Reconnect edges and service control without accessing personal devices."""
from contextlib import ExitStack
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

from src.button_buddy import cli, reconnect as rc


def block(identity, vendor="2dc8", product="2031", virtual=False):
    where = "/devices/virtual/input/" if virtual else "/devices/pci/usb1/1-11/1-11.2/input/"
    return (f"I: Bus=0003 Vendor={vendor} Product={product} Version=0200\n"
            f"S: Sysfs={where}{identity}\nH: Handlers=event13 js0\n")


class ReconnectTests(unittest.TestCase):
    def test_tracks_the_physical_input_instance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "devices"
            path.write_text(block("input96") + "\n" + block("input97", "28de", "11ff", True))
            with patch.object(rc, "INPUTS", path):
                self.assertEqual(rc.identities("2dc8:2031"), {"/devices/pci/usb1/1-11/1-11.2/input/input96"})
                path.write_text("")
                self.assertEqual(rc.identities("2dc8:2031"), set())
                path.unlink()
                with self.assertRaises(OSError):
                    rc.identities("2dc8:2031")

    def test_initial_presence_never_fires(self):
        state = rc.Connections({"pad"})
        self.assertFalse(state.update({"pad"}, 100))

    def test_reconnect_settles_and_fires_once(self):
        state = rc.Connections({"old"})
        self.assertFalse(state.update(set(), 0))
        self.assertFalse(state.update({"new"}, 1))
        self.assertFalse(state.update({"new"}, 1.5))
        self.assertTrue(state.update({"new"}, 2))
        self.assertFalse(state.update({"new"}, 50))

    def test_flapping_disconnects_and_cooldown(self):
        state = rc.Connections(set())
        self.assertFalse(state.update({"pad"}, 0))
        self.assertFalse(state.update(set(), 0.5))
        self.assertFalse(state.update({"pad"}, 1))
        self.assertTrue(state.update({"pad"}, 2))
        self.assertFalse(state.update(set(), 3))
        self.assertFalse(state.update({"pad"}, 4))
        self.assertFalse(state.update({"pad"}, 5))
        self.assertFalse(state.update(set(), 12))
        self.assertFalse(state.update({"pad"}, 13))
        self.assertTrue(state.update({"pad"}, 14))

    def test_instance_replacement_is_detected_without_empty_poll(self):
        state = rc.Connections({"old"})
        self.assertFalse(state.update({"new"}, 1))
        self.assertTrue(state.update({"new"}, 2))

    def test_watch_preview_and_inactive_session_do_not_refresh(self):
        for apply, active in ((False, True), (True, False), (True, True)):
            with self.subTest(apply=apply, active=active), ExitStack() as stack:
                stack.enter_context(patch.object(rc, "identities", side_effect=[set(), {"pad"}, {"pad"}]))
                stack.enter_context(patch.object(rc.time, "monotonic", side_effect=[1, 2]))
                stack.enter_context(patch.object(rc.time, "sleep", side_effect=[None, None, KeyboardInterrupt]))
                stack.enter_context(patch.object(rc.session, "update_environment"))
                stack.enter_context(patch.object(rc.session, "active_desktop", return_value=active))
                refresh = stack.enter_context(patch.object(rc.display, "dpms_refresh"))
                with self.assertRaises(KeyboardInterrupt):
                    rc.watch("2dc8:2031", apply)
                if apply and active:
                    refresh.assert_called_once_with(apply=True)
                else:
                    refresh.assert_not_called()

    def test_preview_does_not_write_and_disable_only_removes_owned_unit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rc, "DIRECTORY", Path(tmp)), \
                patch.object(rc, "manager") as manager:
            parser = cli.parser()
            args = parser.parse_args(["reconnect", "enable", "--id", "2dc8:2031"])
            args.handler(args)
            self.assertFalse((Path(tmp) / rc.UNIT).exists())
            manager.assert_not_called()
            unit = Path(tmp) / rc.UNIT
            unit.write_text("personal unit")
            args = parser.parse_args(["reconnect", "disable", "--apply"])
            with self.assertRaises(ValueError):
                args.handler(args)
            self.assertEqual(unit.read_text(), "personal unit")
            unit.write_text(rc.unit_text("2dc8:2031"))
            args.handler(args)
            self.assertFalse(unit.exists())
            self.assertIn(unittest.mock.call("disable", "--now", rc.UNIT), manager.call_args_list)

    def test_inspector_distinguishes_generated_legacy_modified_and_foreign_units(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rc, "DIRECTORY", Path(tmp)):
            unit = Path(tmp) / rc.UNIT
            self.assertEqual(rc.inspect_unit(), {"state": "missing", "id": None, "trigger": None})
            self.assertIsNone(rc.managed_receiver())
            self.assertFalse(unit.exists())
            for trigger in ("legacy", "connect", "xbox"):
                with self.subTest(trigger=trigger):
                    text = rc.unit_text("2dc8:2031", trigger)
                    unit.write_text(text)
                    self.assertEqual(rc.inspect_unit(), {"state": "pristine", "id": "2dc8:2031",
                                                         "trigger": trigger})
                    self.assertEqual(rc.managed_receiver(), ["2dc8:2031", trigger])
                    self.assertEqual(unit.read_text(), text)
            for text, state in ((rc.unit_text("2dc8:2031") + "# local edit\n", "modified"),
                                (rc.MARKER + "ExecStart=personal-command\n", "modified"),
                                ("personal service", "foreign")):
                with self.subTest(state=state, text=text):
                    unit.write_text(text)
                    self.assertEqual(rc.inspect_unit(), {"state": state, "id": None, "trigger": None})
                    self.assertRaisesRegex(ValueError, "review.*manually", rc.managed_receiver)
                    self.assertEqual(unit.read_text(), text)

    def test_manual_changes_keep_locally_edited_marker_units_untouched(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rc, "DIRECTORY", Path(tmp)), \
                patch.object(rc, "manager") as manager:
            unit = Path(tmp) / rc.UNIT
            content = rc.unit_text("2dc8:2031") + "# preserve my override\n"
            unit.write_text(content)
            for command in (("enable", "--id", "2dc8:2031"), ("disable",)):
                with self.subTest(command=command):
                    args = cli.parser().parse_args(["reconnect", *command, "--apply"])
                    with self.assertRaisesRegex(ValueError, "Left unchanged.*manually"):
                        args.handler(args)
                    self.assertEqual(unit.read_text(), content)
            manager.assert_not_called()

    def test_inspector_never_adopts_symlinks_or_nonregular_files(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rc, "DIRECTORY", Path(tmp)):
            unit = Path(tmp) / rc.UNIT
            other = Path(tmp) / "other.service"
            other.write_text(rc.unit_text("2dc8:2031"))
            unit.symlink_to(other)
            self.assertEqual(rc.inspect_unit()["state"], "foreign")
            self.assertRaises(ValueError, rc.managed_receiver)
            unit.unlink()
            unit.symlink_to(Path(tmp) / "missing")
            self.assertEqual(rc.inspect_unit()["state"], "foreign")
            unit.unlink()
            unit.mkdir()
            self.assertEqual(rc.inspect_unit()["state"], "foreign")
            self.assertEqual(other.read_text(), rc.unit_text("2dc8:2031"))

    def test_failed_enable_removes_the_new_unit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rc, "DIRECTORY", Path(tmp)), \
                patch.dict(rc.os.environ, WAYLAND_DISPLAY="wayland-0"), \
                patch.object(rc.shutil, "which", return_value="/usr/bin/kscreen-doctor"), \
                patch.object(rc, "check_guide"), patch.object(rc, "manager", side_effect=[None, None, None, subprocess.CalledProcessError(1, "restart"), None]), \
                patch.object(rc.subprocess, "run"):
            args = cli.parser().parse_args(["reconnect", "enable", "--id", "2dc8:2031", "--apply"])
            with self.assertRaises(subprocess.CalledProcessError):
                args.handler(args)
            self.assertFalse((Path(tmp) / rc.UNIT).exists())

    def test_id_and_systemd_path_are_validated(self):
        self.assertEqual(rc.device_id("2DC8:2031"), "2dc8:2031")
        for value in ("28de:11ff", "2dc8:2031 --apply", "2dc8:xx"):
            with self.assertRaises(ValueError):
                rc.device_id(value)
        self.assertEqual(rc.quote('/tmp/dad $% "games"'), '"/tmp/dad $$%% \\"games\\""')
        with self.assertRaises(ValueError):
            rc.quote("/tmp/a\nb")


    def test_desktop_requires_confirmation_for_selected_receiver(self):
        from unittest.mock import Mock
        # Import the desktop only on Linux display jobs.
        if not rc.sys.platform.startswith("linux"):
            self.skipTest("desktop Tk is covered on Linux")
        from src.button_buddy.gui import devices
        app = devices.DevicePages()
        app.busy = False
        app.usb = object()
        app.root = object()
        app.controller_unit = {"state": "missing", "id": None, "trigger": None}
        app.refresh_trigger = Mock()
        app.refresh_trigger.get.return_value = "First Xbox tap after connection"
        app.selected = Mock(return_value="1-11.2")
        app.usb_data = {"1-11.2": {"id": "2dc8:2031"}}
        app.notice = Mock()
        app.run = Mock()
        with patch.object(devices.messagebox, "askyesno", return_value=False) as confirm:
            app.enable_reconnect()
            app.run.assert_not_called()
            confirm.return_value = True
            app.enable_reconnect()
            with patch.object(devices, "command") as command:
                app.run.call_args.args[1]()
                command.assert_called_once_with("reconnect", "enable", "--id", "2dc8:2031", "--trigger", "xbox", "--apply")
                app.refresh_trigger.get.return_value = "Controller reconnects"
                app.enable_reconnect()
                app.run.call_args.args[1]()
                command.assert_called_with("reconnect", "enable", "--id", "2dc8:2031", "--trigger", "connect", "--apply")
        app.run.reset_mock()
        app.usb_data["1-11.2"]["id"] = "28de:1304"
        app.enable_reconnect()
        app.run.assert_not_called()
