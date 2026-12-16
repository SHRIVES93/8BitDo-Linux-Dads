"""Controller shortcuts from synthetic Linux packets. Never change a live PC."""
from contextlib import ExitStack
import subprocess
import unittest
from unittest.mock import Mock, patch

from src.button_buddy import pad_shortcuts as pads

USB = {"kind": "usb", "port": "1-3", "id": "2dc8:3106"}
BT = {"kind": "bluetooth", "address": "AA:BB:CC:DD:EE:FF", "adapter": "hci0"}
DEVICE = ("/devices/test/input23", "js5")
PROFILE = {"binding": USB, "id": "one", "model_id": "nso-snes",
           "shortcuts": {"steam": "start-select", "refresh": "select-a", "sleep": "start-select-b"}}
MAPPING = (pads.B, pads.A, 0x133, pads.START, pads.SELECT)
B, A, OTHER, START, SELECT = range(5)


def packet(button, down=1, kind=pads.js.BUTTON):
    return pads.js.EVENT.pack(42, down, kind, button)


class ShortcutTests(unittest.TestCase):
    def setUp(self):
        scope = ExitStack()
        self.addCleanup(scope.close)
        self.patch = lambda *args, **kwargs: scope.enter_context(patch.object(*args, **kwargs))
        self.open = self.patch(pads.js, "open_mapped", return_value=(70, MAPPING))
        self.close = self.patch(pads.os, "close")
        self.read = self.patch(pads.os, "read", side_effect=BlockingIOError)
        self.run = self.patch(pads.subprocess, "run")
        self.steam = self.patch(pads.steam, "big_picture")
        self.patch(pads.config, "load", return_value={"START_STEAM": "0"})
        self.patch(pads.session, "update_environment")
        self.desktop = self.patch(pads.session, "active_desktop", return_value=True)
        self.patch(pads, "_reset", pads.threading.Event())

    def test_only_continuous_exact_holds_in_either_order(self):
        for chord, seconds, action in (((START, SELECT), 2, "steam"), ((SELECT, A), 2, "refresh"),
                                       ((B, SELECT, START), 4, "sleep")):
            pad = pads._Pad(DEVICE, PROFILE)
            self.read.side_effect = [b"".join(packet(button) for button in chord), BlockingIOError,
                                     BlockingIOError, BlockingIOError, packet(chord[0], 0), BlockingIOError]
            self.assertIsNone(pad.ready(1))
            self.assertIsNone(pad.ready(1 + seconds - 0.01))
            self.assertEqual(pad.ready(1 + seconds), action)
            self.assertIsNone(pad.ready(1 + seconds))
            pad.close()

    def test_initial_holds_overflow_extra_buttons_and_queued_releases(self):
        down = packet(SELECT) + packet(START)
        for first, tail in (
                (packet(SELECT, 1, 129) + packet(START), b""),
                (down, packet(SELECT, 1, 129)),
                (down, packet(OTHER) + packet(OTHER, 0)),
                (down + packet(B), packet(B, 0)),
                (down, packet(SELECT, 0))):
            pad = pads._Pad(DEVICE, PROFILE)
            self.read.side_effect = [first, BlockingIOError] + ([tail] if tail else []) + [
                BlockingIOError, BlockingIOError, packet(SELECT, 0) + packet(START, 0) + down,
                BlockingIOError, BlockingIOError]
            self.assertIsNone(pad.ready(0))
            self.assertIsNone(pad.ready(5))
            self.assertIsNone(pad.ready(10))
            self.assertIsNone(pad.ready(12))
            self.assertEqual(pad.ready(14), "steam")
            pad.close()

    def test_missing_select_and_malformed_packets_never_suspend(self):
        self.open.return_value = (70, (pads.B, pads.A, 0x133, pads.START))
        pad = pads._Pad(DEVICE, PROFILE)
        self.read.side_effect = [packet(START) + packet(SELECT) + packet(B), BlockingIOError,
                                 BlockingIOError, b"x"]
        self.assertIsNone(pad.ready(0))
        self.assertIsNone(pad.ready(5))
        self.assertRaises(OSError, pad.ready, 6)
        pad.close()
        self.run.assert_not_called()

    def watch(self, profiles, chord, on_tick=lambda tick: None):
        from src.button_buddy import controller_wake
        self.metadata = self.patch(pads.controller_profiles, "path").return_value.lstat
        self.metadata.side_effect = FileNotFoundError
        self.load = self.patch(pads.controller_profiles, "load", return_value=profiles)
        self.lookup = self.patch(controller_wake, "gamepads", return_value=dict([DEVICE]))
        clock = self.patch(pads, "_clock", return_value=0)
        down = b"".join(packet(button) for button in chord)
        self.read.side_effect = ([down] if chord else []) + [BlockingIOError] * 100
        stop = Mock()
        stop.is_set.side_effect = lambda: clock.return_value > 6

        def advance(_):
            clock.return_value += 0.5
            on_tick(clock.return_value)

        stop.wait.side_effect = advance
        pads._watch(stop)

    def test_off_and_unlinked_skip_device_discovery(self):
        self.watch([{"binding": USB}, {**PROFILE, "binding": None},
                    {**PROFILE, "shortcuts": dict.fromkeys(PROFILE["shortcuts"], "off")}], ())
        self.lookup.assert_not_called()
        self.open.assert_not_called()
        self.load.assert_called_once()
        self.assertGreater(self.metadata.call_count, 1)

    def test_steam_respects_saved_settings_on_bluetooth(self):
        self.watch([{**PROFILE, "binding": BT}], (START, SELECT))
        self.lookup.assert_called_with(BT)
        self.steam.assert_called_once_with({"START_STEAM": "0"})
        self.run.assert_not_called()

    def test_refresh_uses_guarded_dpms_only(self):
        self.watch([PROFILE], (SELECT, A))
        self.run.assert_called_once_with([str(pads.session.ROOT / "bin/8bitdo-linux"), "display", "refresh", "--apply"],
                                         check=True, timeout=30, stdin=subprocess.DEVNULL)
        self.steam.assert_not_called()

    def test_only_one_sleep_request_until_fresh_press(self):
        self.watch([PROFILE], (START, SELECT, B))
        self.run.assert_called_once_with(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)
        self.steam.assert_not_called()
        self.assertEqual(self.close.call_count, self.open.call_count)

    def test_resume_drops_prior_hold(self):
        self.watch([PROFILE], (START, SELECT, B), lambda tick: pads.reset() if tick == 3 else None)
        self.run.assert_not_called()

    def test_gamepad_disappears_during_last_check(self):
        def detach():
            self.lookup.return_value = {}
            return True

        self.desktop.side_effect = detach
        self.watch([PROFILE], (START, SELECT, B))
        self.desktop.assert_called_once()
        self.run.assert_not_called()

    def test_unlink_during_last_check(self):
        def unlink():
            self.load.return_value = []
            return True

        self.desktop.side_effect = unlink
        self.watch([PROFILE], (START, SELECT, B))
        self.desktop.assert_called_once()
        self.run.assert_not_called()

    def test_inactive_desktop_and_missing_joystick_access(self):
        self.desktop.return_value = False
        self.watch([PROFILE], (START, SELECT, B))
        self.desktop.assert_called_once()
        self.run.assert_not_called()
        self.open.side_effect = PermissionError
        self.watch([PROFILE], (START, SELECT, B))
        self.run.assert_not_called()

    def test_sleep_disabled_and_extra_controller_inputs(self):
        no_sleep = {**PROFILE, "shortcuts": {**PROFILE["shortcuts"], "sleep": "off"}}
        self.watch([no_sleep], (START, SELECT, B))
        self.run.assert_not_called()
        self.steam.assert_not_called()
        self.watch([PROFILE], (START, SELECT, B, OTHER))
        self.run.assert_not_called()
        self.steam.assert_not_called()

    def test_queued_release_during_session_recheck_cancels_action(self):
        def release():
            self.read.side_effect = [packet(B, 0)] + [BlockingIOError] * 100
            return True

        self.desktop.side_effect = release
        self.watch([PROFILE], (START, SELECT, B))
        self.desktop.assert_called_once()
        self.run.assert_not_called()

    def test_full_queue_resync_while_holding_sleep_is_not_a_new_press(self):
        pad = pads._Pad(DEVICE, PROFILE)
        chord = (START, SELECT, B)
        down = b"".join(packet(button) for button in chord)
        resync = b"".join(packet(i, int(i in chord), 129) for i in range(5))
        resync += b"".join(packet(i, 0, 130) for i in range(6))
        self.read.side_effect = [down, BlockingIOError, packet(0, 50, 2) * 64, resync, BlockingIOError,
                                 BlockingIOError, BlockingIOError]
        self.assertIsNone(pad.ready(0))
        self.assertIsNone(pad.ready(4))
        self.assertIsNone(pad.ready(8))
        self.assertIsNone(pad.ready(12))
        pad.close()

    def test_idle_metadata_change_picks_up_options_without_restarting(self):
        def enable(tick):
            if tick == 2:
                self.metadata.side_effect = None
                self.load.return_value = [PROFILE]

        self.watch([], (START, SELECT, B), enable)
        self.run.assert_called_once()

    def test_connected_idle_pad_does_not_poll_bluetooth(self):
        self.watch([{**PROFILE, "binding": BT}], ())
        self.lookup.assert_called_once_with(BT)
        self.load.assert_called_once()
