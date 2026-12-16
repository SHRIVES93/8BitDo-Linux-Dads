"""Exercise the Pro 3 relay without opening an input device or suspending."""
from contextlib import ExitStack
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from src.button_buddy import pro3_input as p


def event(code, value, kind=p.KEY, stamp=100.2):
    return SimpleNamespace(type=kind, code=code, value=value, timestamp=lambda: stamp)


class RelayTests(unittest.TestCase):
    def setUp(self):
        self.now = patch.object(p.time, "time", return_value=100)
        self.addCleanup(self.now.stop)
        self.clock = self.now.start()

    def relay(self, source="xpad", layout="xinput", held=()):
        self.out, self.action = Mock(), Mock()
        self.clock.return_value = 100
        self.pad = p._Relay(source, layout, self.out, self.action, held)
        self.clock.return_value = 100.5

    def key(self, code, value=1, stamp=100.2):
        self.pad.event(event(code, value, stamp=stamp))

    def test_faces_and_shortcuts_follow_physical_positions(self):
        for source, physical in (("xpad", (304, 305, 307, 308)), ("nintendo", (304, 305, 308, 307))):
            for layout, logical in (("xinput", (304, 305, 307, 308)), ("switch", (305, 304, 308, 307))):
                with self.subTest(source=source, layout=layout):
                    self.relay(source, layout)
                    for key in physical:
                        self.key(key)
                        self.key(key, 0)
                    self.assertEqual(self.out.write.call_args_list,
                                     [call(1, key, v) for key in logical for v in (1, 0)])
                    self.out.reset_mock()
                    for button in (305, 307):
                        key = physical[logical.index(button)]
                        self.key(p.HOME)
                        self.key(key)
                        self.key(key, 2)
                        self.key(key, 1)
                        self.key(key, 0)
                        self.key(key)
                        self.key(p.HOME, 0)
                        self.key(key, 0)
                    self.assertEqual(self.action.call_args_list, [call("suspend"), call("refresh")])
                    self.out.write.assert_not_called()

    def test_home_and_other_chords_reach_games(self):
        self.relay()
        for second in (p.A, p.Y, 0x136):
            self.key(p.HOME)
            self.key(second)
            self.key(second, 0)
            self.key(p.HOME, 0)
            self.assertEqual(self.out.write.call_args_list, [
                call(1, p.HOME, 1), call(1, second, 1), call(1, second, 0), call(1, p.HOME, 0)])
            self.out.reset_mock()
        self.action.assert_not_called()
        self.key(p.HOME)
        self.key(p.HOME, 0)
        self.action.assert_called_once_with("home")
        self.assertEqual(self.out.write.call_args_list, [call(1, p.HOME, 1), call(1, p.HOME, 0)])
        self.out.syn.assert_called_once()

    def test_no_actions_on_startup_holds_wrong_order_or_stale_input(self):
        self.relay(held=[p.HOME])
        self.key(p.B)
        self.key(p.HOME, 0)
        self.key(p.B, 0)
        self.out.write.assert_not_called()
        self.key(p.B)
        self.key(p.HOME)
        self.key(p.B, 0)
        self.key(p.HOME, 0)
        for first, second, now in ((99, 100.3, 100.4), (100, 100.1, 102), (100, 105, 105.1)):
            self.clock.return_value = now
            self.key(p.HOME, stamp=first)
            self.key(p.B, stamp=second)
            self.key(p.B, 0, stamp=second)
            self.key(p.HOME, 0, stamp=second)
        self.action.assert_not_called()

    def test_sticks_dpad_triggers_only_gamepad_keys_and_syn(self):
        for source in ("xpad", "nintendo"):
            self.relay(source)
            for code in p.STICKS_AND_HAT:
                self.pad.event(event(code, -1, p.ABS))
            for button, axis in p.TRIGGERS.items():
                if source == "nintendo":
                    self.key(button)
                    self.key(button, 0)
                else:
                    self.pad.event(event(axis, 255, p.ABS))
                    self.pad.event(event(axis, 0, p.ABS))
            self.key(30)
            self.pad.event(event(99, 1, p.ABS))
            self.pad.event(event(0, 0, p.SYN))
            self.assertEqual(self.out.write.call_args_list,
                             [call(3, axis, -1) for axis in p.STICKS_AND_HAT] +
                             [call(3, axis, v) for axis in (2, 5) for v in (255, 0)])
            self.out.syn.assert_called_once()


class DeviceTests(unittest.TestCase):
    node = "/dev/input/event7"
    target = (node, "1-11.2", "2dc8:310b")

    def setUp(self):
        scope = ExitStack()
        self.addCleanup(scope.close)
        root = Path(scope.enter_context(tempfile.TemporaryDirectory()))
        scope.enter_context(patch.object(p.usb, "INPUT", root))
        entry = root / "event7"
        entry.mkdir()
        (entry / "dev").write_text("1:2")
        receiver = root / "1-11" / "1-11.2"
        (receiver / "input").mkdir(parents=True)
        (receiver / "idVendor").write_text("2dc8")
        (receiver / "idProduct").write_text("310b")
        self.product = receiver / "product"
        self.product.write_text("8BitDo Pro 3 Receiver")
        self.driver = receiver / "input" / "driver"
        (root / "xpad").mkdir()
        self.driver.symlink_to(root / "xpad")
        input_path = receiver / "input" / "input7"
        input_path.mkdir()
        (entry / "device").symlink_to(input_path)
        opened = SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=p.os.makedev(1, 2))
        scope.enter_context(patch.object(p, "os", wraps=p.os))
        p.os.fstat.return_value = opened
        p.os.access.return_value = True
        self.ev = Mock()
        scope.enter_context(patch.object(p, "_evdev", return_value=self.ev))
        self.pad = self.ev.InputDevice.return_value
        self.pad.info = SimpleNamespace(bustype=3, vendor=0x2dc8, product=0x310b)
        self.pad.active_keys.return_value = []
        self.caps = {1: list(p.BUTTONS), 3: [(axis, object()) for axis in (*p.STICKS_AND_HAT, 2, 5)]}
        self.pad.capabilities.return_value = self.caps
        self.virtual = self.ev.UInput.return_value
        self.ready, self.action = Mock(), Mock()

    def test_read_only_probe_and_fail_closed(self):
        self.assertEqual(p.probe(*self.target), "xpad")
        self.pad.close.assert_called_once()
        for args in (("/dev/input/js0", *self.target[1:]), (self.node, "1-11", "2dc8:310b"),
                     (self.node, "1-11.2", "2dc8:3109")):
            with self.assertRaises(ValueError):
                p.probe(*args)
        p.os.access.return_value = False
        with self.assertRaisesRegex(RuntimeError, "uinput"):
            p.probe(*self.target)
        p.os.access.return_value = True
        self.caps[1].extend((0x2c0, 0x225))
        self.assertEqual(p.probe(*self.target), "xpad")
        self.caps[1].append(30)
        with self.assertRaises(ValueError):
            p.probe(*self.target)
        self.caps[1].remove(30)
        self.caps[1].remove(p.HOME)
        with self.assertRaises(ValueError):
            p.probe(*self.target)
        self.pad.grab.assert_not_called()
        self.ev.UInput.assert_not_called()

    def test_denied_gamepad_open_explains_access_without_creating_a_virtual_pad(self):
        self.ev.InputDevice.side_effect = PermissionError(13, "Permission denied", self.node)
        with self.assertRaisesRegex(RuntimeError, r"read /dev/input/event7.*Look again"):
            p.probe(*self.target)
        self.pad.grab.assert_not_called()
        self.ev.UInput.assert_not_called()
        p.os.access.assert_not_called()

    def test_same_id_receiver_swap_during_setup_is_not_grabbed(self):
        def swap(*args, **kwargs):
            self.product.write_text("Other receiver")
            return self.virtual

        self.ev.UInput.side_effect = swap
        with self.assertRaises(ValueError):
            p.run(*self.target, "xinput", self.action, self.ready, lambda: True)
        self.ready.assert_not_called()
        self.pad.grab.assert_not_called()
        self.pad.close.assert_called_once()
        self.virtual.close.assert_called_once()

    def test_hid_nintendo_uses_synthetic_trigger_axes(self):
        self.driver.unlink()
        fake = self.driver.parent / "nintendo"
        fake.mkdir()
        self.driver.symlink_to(fake)
        self.caps[1].extend([0x138, 0x139, 0x135])
        self.caps[3] = self.caps[3][:-2]
        self.assertEqual(p.probe(*self.target), "nintendo")
        mapped = p._capabilities(self.pad, "nintendo")
        self.assertEqual([item[0] for item in mapped[3]], [0, 1, 2, 3, 4, 5, 16, 17])
        self.assertFalse(set(mapped[1]) & {0x138, 0x139, 0x135})

    def test_running_pad_forwards_input_and_releases_on_session_change(self):
        self.pad.read.return_value = [event(p.B, 1), event(p.B, 0), event(p.REPORT, 0, p.SYN)]
        active = Mock(side_effect=[True, False])
        with patch.object(p.select, "select", side_effect=[([1], [], []), ([], [], [])]), \
                patch.object(p.time, "monotonic", side_effect=[0, 0, 0.1, 0.1, 1.1]):
            p.run(*self.target, "switch", self.action, self.ready, active)
        self.ready.assert_called_once()
        self.assertEqual(self.virtual.write.call_args_list[-2:], [call(1, p.A, 1), call(1, p.A, 0)])
        self.assertEqual(self.ev.UInput.call_args.kwargs["name"], "PudgyPad Pro 3")
        self.assertEqual(self.ev.UInput.call_args.kwargs["vendor"], 0x045e)
        self.assertEqual(self.ev.UInput.call_args.kwargs["product"], 0x028e)
        self.assertEqual(set(self.ev.UInput.call_args.args[0]), {p.KEY, p.ABS})
        self.pad.ungrab.assert_called_once()
        self.pad.close.assert_called_once()
        self.virtual.close.assert_called_once()

    def test_disconnect_or_overflow_releases_both_devices(self):
        for reason in (OSError("unplugged"), [event(p.DROPPED, 0, p.SYN)]):
            self.ev.reset_mock()
            self.ready.reset_mock()
            self.pad.read.side_effect = [reason]
            with patch.object(p.select, "select", return_value=([1], [], [])), self.assertRaises(OSError):
                p.run(*self.target, "switch", self.action, self.ready, lambda: True)
            self.ready.assert_called_once()
            self.pad.grab.assert_called_once()
            self.pad.ungrab.assert_called_once()
            self.pad.close.assert_called_once()
            self.virtual.close.assert_called_once()
            self.pad.write.assert_not_called()
            self.action.assert_not_called()

    def test_missing_output_or_stopped_service_does_not_grab(self):
        p.run(*self.target, "xinput", self.action, self.ready, lambda: False)
        self.virtual.device = None
        with self.assertRaises(RuntimeError):
            p.run(*self.target, "xinput", self.action, self.ready, lambda: True)
        self.pad.grab.assert_not_called()
        self.ready.assert_not_called()
        self.assertEqual(self.pad.close.call_count, 2)
        self.assertEqual(self.virtual.close.call_count, 2)
