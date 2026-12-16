"""Synthetic input changes and logind events. Never sleep or touch real devices."""
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from src.button_buddy import (bluetooth, browser_api, config, controller_profiles as profiles,
                              controller_wake as wake, display, doctor, pad_shortcuts, reconnect,
                              session, usb, verification)

USB = {"kind": "usb", "port": "1-3", "id": "2dc8:3106"}
BT = {"kind": "bluetooth", "adapter": "hci1", "address": "AA:BB:CC:DD:EE:FF"}
PHYSICAL = "/devices/pci0000:00/usb1/1-3/1-3:1.0/input/input21"
RADIO = "/devices/virtual/misc/uhid/0005:057E:2017.0003/input/input22"
KEYS = {"steam": "start-select", "refresh": "select-b", "sleep": "start-select-b"}


def pad(path=PHYSICAL, bus="0003", address=""):
    return (f"I: Bus={bus} Vendor=045e Product=028e Version=0110\n"
            f"S: Sysfs={path}\nU: Uniq={address}\nH: Handlers=event9 js1 \n\n")


class WakeTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.temp = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.mock(config, 'CONFIG', self.temp / 'config')
        self.mock(usb, 'USB', self.temp)
        port = self.temp / USB["port"]
        port.mkdir()
        (port / 'idVendor').write_text('2dc8')
        (port / 'idProduct').write_text('3106')
        self.nodes = self.temp / "inputs"
        self.nodes.write_text('')
        self.mock(reconnect, 'INPUTS', self.nodes)
        self.now = self.slept = 0
        self.mock(wake, 'time', monotonic=lambda: self.now, sleep=self.tick)
        self.mock(wake, '_elapsed_sleep', side_effect=lambda: self.slept)
        self.mock(session, 'update_environment')
        self.mock(session, 'active_desktop', return_value=True)
        self.mock(doctor, '_desktop', return_value='Plasma')
        self.mock(session, 'STEAM_HOOK', self.temp / 'absent')
        self.mock(session.shutil, 'which', return_value='/bin/mock')
        self.mock(session, 'controller_refresh')
        self.mock(session, 'big_picture')
        self.mock(session, 'resume')
        self.stack.enter_context(patch.dict(os.environ, WAYLAND_DISPLAY='wayland-test'))

    def mock(self, module, attr, *args, **kwargs):
        return self.stack.enter_context(patch.object(module, attr, *args, **kwargs))

    def tick(self, duration):
        self.now += duration

    def save(self, identity=None, **changes):
        return profiles.save(changes, profile_id=identity, expected_revision=profiles.snapshot()[1])[0]

    def arm(self, binding=USB):
        self.saved = self.save(binding=binding, model_id="nso-snes", wake_launch=True,
                               connection_type="bluetooth" if binding == BT else "adapter2")
        before = wake.prepare()
        self.slept += 45
        return before

    def test_default_does_not_replace_normal_resume(self):
        self.save(binding=USB, model_id="nso-snes")
        session._after_sleep(wake.prepare())
        session.resume.assert_called_once_with(automatic=True)
        session.big_picture.assert_not_called()

    def test_disconnect_and_real_resume_request_one_dpms_and_one_launch(self):
        before = self.arm()
        self.nodes.write_text(pad())
        self.assertTrue(wake.owns_reconnect(USB["id"], USB["port"]))
        self.assertFalse(wake.owns_reconnect(USB["id"], "1-1"))
        configured = dict(config.load(), REFRESH_DISPLAY_MODE="1", OPEN_STEAM_BIG_PICTURE="0")
        with patch.object(config, 'load', return_value=configured), patch.object(display, "cycle") as cycle:
            session._after_sleep(before)
            session._after_sleep(None)
        self.assertEqual(self.now, int(configured["RESUME_DELAY"]))
        session.controller_refresh.assert_called_once_with()
        session.big_picture.assert_called_once_with(configured)
        cycle.assert_not_called()
        session.resume.assert_not_called()

    def test_session_requires_real_sleep_and_preparation(self):
        before = self.arm()
        self.slept = 0
        self.nodes.write_text(pad())
        session._after_sleep(None)
        session._after_sleep(before)
        session.big_picture.assert_not_called()
        session.controller_refresh.assert_not_called()

    def test_same_input_new_number_unrelated_port_virtual_and_wrong_id_do_not_fire(self):
        self.nodes.write_text(pad())
        before = self.arm()
        self.nodes.write_text(pad().replace('js1', 'js8') + pad(PHYSICAL.replace('1-3','1-4')) +
                              pad('/devices/virtual/input/input90'))
        self.assertIsNone(wake.match(before, 0))
        self.assertLessEqual(self.now, wake.WINDOW + 0.25)
        (self.temp / USB['port'] / 'idProduct').write_text('3107')
        self.nodes.write_text(pad(PHYSICAL + '/input31'))
        self.assertFalse(wake.gamepads(USB))

    def test_bluetooth_requires_controller_address_and_the_saved_radio(self):
        before = self.arm(BT)
        self.nodes.write_text(pad(RADIO, '0005', BT['address'].lower()))
        with patch.object(bluetooth, '_run', return_value='b true\n') as query:
            self.assertEqual(wake.gamepads(BT), {RADIO: 'js1'})
            self.assertIn('/org/bluez/hci1/dev_AA_BB_CC_DD_EE_FF', query.call_args.args)
            session._after_sleep(before)
            session.big_picture.assert_called_once()
            query.return_value = 'b false\n'
            self.assertFalse(wake.gamepads(BT))
            query.side_effect = RuntimeError()
            self.assertFalse(wake.gamepads(BT))
            query.reset_mock()
            self.assertFalse(wake.gamepads(dict(BT, address="00:00:00:11:22:33")))
            query.assert_not_called()

    def test_late_input_can_settle_and_another_pad_can_survive_the_delay(self):
        self.save(binding=dict(USB, port="1-5"), wake_launch=True)
        before = self.arm()
        def inputs(binding, **kwargs):
            return {binding["port"]} if binding["port"] == "1-3" or self.now < 2 else set()
        with patch.object(wake, "_inputs", side_effect=inputs):
            self.assertEqual(wake.match(before, 5), self.saved)
        self.now = 0
        with patch.object(wake, "_inputs", side_effect=lambda *a, **k: {PHYSICAL} if self.now >= 14.25 else set()):
            self.assertIsNotNone(wake.match(before, 0))

    def test_a_second_suspend_cancels_pending_work(self):
        before = self.arm()
        self.nodes.write_text(pad())
        canceled = session.threading.Event()
        canceled.set()
        session._controller_resume(before, canceled)
        session.controller_refresh.assert_not_called()
        session.big_picture.assert_not_called()

    def test_flapping_pad_never_settles(self):
        before = self.arm()
        with patch.object(wake, "_inputs", side_effect=lambda *a, **k: {PHYSICAL} if self.now < .75 else set()):
            self.assertIsNone(wake.match(before, 0))

    def test_unlink_while_waiting_cancels_launch(self):
        before = self.arm()
        self.nodes.write_text(pad())
        def tick(duration):
            self.tick(duration)
            if self.now >= 1:
                self.save(self.saved["id"], binding=None)
        wake.time.sleep = tick
        session._after_sleep(before)
        session.big_picture.assert_not_called()
        session.resume.assert_not_called()

    def test_screen_failure_does_not_disable_steam_or_duplicate_an_external_hook(self):
        before = self.arm()
        self.nodes.write_text(pad())
        session.controller_refresh.side_effect = RuntimeError("screen unavailable")
        session._after_sleep(before)
        session.big_picture.assert_called_once()
        session.STEAM_HOOK.touch(mode=0o700)
        session._after_sleep(before)
        session.big_picture.assert_called_once()

    def test_inactive_desktop_cannot_trigger(self):
        before = self.arm()
        self.nodes.write_text(pad())
        session.active_desktop.return_value = False
        session._after_sleep(before)
        session.controller_refresh.assert_not_called()
        session.big_picture.assert_not_called()

    def test_login1_consumes_snapshot_once_and_resets_holds(self):
        prefix = '/org/freedesktop/login1: org.freedesktop.login1.Manager.PrepareForSleep '
        child = MagicMock()
        child.__enter__.return_value.stdout = [prefix+'(true,)', prefix+'(false,)', prefix+'(false,)']
        with patch.object(session.subprocess, 'Popen', return_value=child), \
                patch.object(pad_shortcuts, 'start') as start, patch.object(pad_shortcuts, 'reset') as reset, \
                patch.object(session, '_after_sleep') as after:
            self.assertRaises(RuntimeError, session.listen)
            self.assertIsInstance(after.call_args_list[0].args[0], wake.BeforeSleep)
            self.assertIsNone(after.call_args_list[1].args[0])
            self.assertEqual(reset.call_count, 3)
            start.return_value.set.assert_called_once()

    def test_actions_need_consent_and_link_and_are_reset_on_identity_change(self):
        saved = self.save(binding=USB, model_id="nso-snes")
        request = dict(id=saved["id"], revision=profiles.snapshot()[1],
                       changes={"shortcuts": KEYS, "wake_launch": True, "connection_type": "adapter2"})
        with self.assertRaises(browser_api.RequestError) as error:
            browser_api._profile_save(request)
        self.assertEqual(error.exception.code, "confirmation_required")
        browser_api._profile_save(dict(request, confirm=True))
        self.assertEqual(self.save(saved["id"], nickname="Desk")["shortcuts"], KEYS)
        new = self.save(saved["id"], connection_type="receiver")
        self.assertFalse(profiles.automation_enabled(new))
        self.save(saved["id"], wake_launch=True)
        self.assertFalse(profiles.automation_enabled(self.save(saved["id"], binding=BT)))
        self.save(saved["id"], shortcuts=KEYS)
        self.assertFalse(profiles.automation_enabled(self.save(saved["id"], model_id="nso-nes")))

    def test_reject_unbound_and_invalid_actions(self):
        for options in (dict(wake_launch=True), dict(shortcuts=KEYS), dict(binding=USB, connection_type='bluetooth'),
                        dict(binding=BT, connection_type='adapter'), dict(binding=USB, wake_launch=1),
                        dict(binding=USB, shortcuts=dict(KEYS, sleep='select-b')),
                        dict(binding=USB, shortcuts=dict(KEYS, refresh='start-select')),
                        dict(binding=USB, shortcuts={"steam": "start-select"})):
            with self.subTest(options=options):
                self.assertRaises(profiles.ProfileError, self.save, **options)

    def test_verification_is_per_model_and_path_but_not_nickname(self):
        saved = self.save(binding=USB, model_id='nso-snes', connection_type='adapter')
        target = dict(USB, key=USB["port"], kind="controller")
        original = verification.identity(target)
        self.save(saved['id'], nickname="Sofa")
        self.assertEqual(original, verification.identity(target))
        self.save(saved['id'], connection_type="adapter2")
        self.assertNotEqual(original, verification.identity(target))
        self.save(saved['id'], connection_type="adapter", model_id='nso-nes')
        self.assertNotEqual(original, verification.identity(target))
