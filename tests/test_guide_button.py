"""Synthetic Linux joystick packets and connection lifetimes."""
from contextlib import ExitStack
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from src.button_buddy import guide_button as gb, reconnect as rc, cli


def packet(number, value, kind=gb.BUTTON):
    return gb.EVENT.pack(100, value, kind, number)


class GuideTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.path = "/devices/pci/usb1/1-11/1-11.2/input/input92"
        self.open = self.stack.enter_context(patch.object(os, "open", return_value=42))
        self.close = self.stack.enter_context(patch.object(os, "close"))
        self.resolve = self.stack.enter_context(patch.object(Path, "resolve", return_value=Path("/sys" + self.path)))
        mapping = [0] * 512
        mapping[8] = gb.BTN_MODE
        self.ioctl = self.stack.enter_context(patch.object(gb.fcntl, "ioctl", return_value=gb.BUTTON_MAP.pack(*mapping)))
        self.read = self.stack.enter_context(patch.object(os, "read"))
        self.guide = gb.Joystick(self.path, "js7")

    def test_map_and_standalone_release(self):
        self.open.assert_called_once_with("/dev/input/js7", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        self.ioctl.assert_called_once_with(42, 0x84006A34, bytes(1024))
        self.read.side_effect = [packet(8, 1), BlockingIOError(), packet(8, 0), packet(8, 0)]
        self.assertEqual([self.guide.tapped() for _ in range(4)], [False, False, True, False])

    def test_initial_state_motion_and_chords_do_not_refresh(self):
        down, up = packet(8, 1), packet(8, 0)
        for events in [packet(8, 1, 129) + up, packet(8, 1, 2), up, packet(2, 1) + packet(2, 0),
                       down + packet(2, 1) + packet(2, 0) + up,
                       packet(1, 1) + down + up + packet(1, 0), down + packet(8, 0, 129)]:
            self.read.return_value = events
            self.assertFalse(self.guide.tapped())
        self.read.return_value = down + up
        self.assertTrue(self.guide.tapped())

    def test_missing_button_and_reused_node_fail_closed(self):
        self.ioctl.return_value = bytes(1024)
        with self.assertRaises(ValueError):
            gb.Joystick(self.path, "js7")
        for reused in ("/sys/devices/virtual/input/input93",
                       "/sys/devices/pci/usb1/1-11/1-11.3/input/input93"):
            self.resolve.return_value = Path(reused)
            with self.assertRaises(OSError):
                gb.Joystick(self.path, "js7")
        self.assertEqual(self.close.call_count, 3)
        with self.assertRaises(ValueError):
            gb.Joystick(self.path, "event13")

    def test_one_refresh_per_connection_and_rearm_on_new_input(self):
        first = {self.path: "js7"}
        other = {self.path + "9": "js0"}
        discover = Mock(side_effect=[{}, first, first, first, {}, other, KeyboardInterrupt])
        self.read.side_effect = [packet(8, 0, 129), packet(8, 1) + packet(8, 0), packet(8, 1) + packet(8, 0)]
        self.resolve.side_effect = [Path("/sys" + self.path), Path("/sys" + self.path + "9")]
        refresh = Mock(return_value=True)
        with patch.object(gb.time, "sleep"), self.assertRaises(KeyboardInterrupt):
            gb.watch(discover, refresh)
        self.assertEqual(refresh.call_count, 2)
        self.assertEqual(self.read.call_count, 3)
        self.assertEqual(self.close.call_count, 2)

    def test_watch_preview_and_inactive_desktop(self):
        with patch.object(gb, "watch", side_effect=lambda discover, callback: callback()), \
                patch.object(rc.session, "active_desktop", side_effect=[False, True]), \
                patch.object(rc.session, "update_environment"), patch.object(rc.display, "dpms_refresh") as refresh:
            rc.watch_guide("2dc8:2031")
            rc.watch_guide("2dc8:2031", True)
            refresh.assert_not_called()
            rc.watch_guide("2dc8:2031", True)
            refresh.assert_called_once_with(apply=True)

    def test_xbox_default_and_automatic_override(self):
        parser = cli.parser()
        for operation in ("enable", "watch"):
            command = ["reconnect", operation, "--id", "2dc8:2031"]
            self.assertEqual(parser.parse_args(command).trigger, "xbox")
            self.assertEqual(parser.parse_args(command + ["--trigger", "connect"]).trigger, "connect")
        self.assertIn("--trigger xbox --apply", rc.unit_text("2dc8:2031"))
        self.assertIn("--trigger connect --apply", rc.unit_text("2dc8:2031", "connect"))

    def test_explicit_trigger_is_persisted(self):
        args = cli.parser().parse_args(["reconnect", "watch", "--id", "2dc8:2031", "--trigger", "xbox"])
        with patch.object(rc, "watch_guide") as watch:
            args.handler(args)
            watch.assert_called_once_with("2dc8:2031", False, None)
        self.assertIn("--trigger xbox --apply", rc.unit_text("2dc8:2031", "xbox"))

    def test_exact_port_reaches_both_runtime_watchers(self):
        for trigger, handler in (("xbox", "watch_guide"), ("connect", "watch")):
            args = cli.parser().parse_args(["reconnect", "watch", "--id", "2dc8:2031",
                                            "--port", "1-11.2", "--trigger", trigger])
            with patch.object(rc, handler) as watch:
                args.handler(args)
                watch.assert_called_once_with("2dc8:2031", False, "1-11.2")
