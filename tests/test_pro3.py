"""Exercise real layout files, browser reviews and fake systemd/USB state."""
from argparse import Namespace
from contextlib import ExitStack
from pathlib import Path
import os
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from src.button_buddy import (api, browser_api as web, config, dependencies, display,
                              pro3, pro3_test, reconnect, session, steam, systemd, usb, verification)

TARGET = {"kind": "usb", "port": "1-11.4", "id": "2dc8:310b"}
PORT, ID = TARGET["port"], TARGET["id"]


class Pro3Tests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.mock(config, "CONFIG", root / "config")
        self.mock(reconnect, "DIRECTORY", root / "units")
        self.target = pro3.path(PORT)
        self.device = {**TARGET, "name": "8BitDo Pro 3 Receiver", "gamepads": ["/dev/input/event8"],
                       "xpad_candidate": False}
        self.select = self.mock(usb, "selected", return_value=self.device)
        self.deps = self.mock(dependencies, "check", return_value={"ready": True})
        self.probe = self.mock(pro3.pro3_input, "probe", return_value="xpad")
        self.mock(session, "desktop_problem", return_value=None)
        self.mock(api, "_display_available", return_value=True)
        self.mock(web, "_normal_user")
        self.enabled = self.active = self.fail_start = False
        self.status = ""
        self.pid = 0
        self.show = self.mock(systemd, "unit_state", side_effect=self.state)
        self.manager = self.mock(reconnect, "manager", side_effect=self.manage)

    def mock(self, obj, name, *args, **kwargs):
        return self.stack.enter_context(patch.object(obj, name, *args, **kwargs))

    def state(self, name, **_):
        self.assertEqual(name, self.target.name)
        if not self.target.exists():
            return {"LoadState": "not-found", "ActiveState": "inactive"}
        return {"LoadState": "loaded", "FragmentPath": str(self.target), "MainPID": str(self.pid),
                "ActiveState": "active" if self.active else "inactive",
                "UnitFileState": "enabled" if self.enabled else "disabled", "StatusText": self.status}

    def manage(self, action, *args):
        if action == "daemon-reload":
            return
        self.assertEqual(args[-1], self.target.name)
        if action == "enable":
            self.enabled = True
        if action == "disable":
            self.enabled = False
            if "--now" in args:
                self.active = False
        if action == "restart":
            self.active = True
            self.status = "Waiting: input busy" if self.fail_start else "Mapping " + pro3.saved(PORT, ID)
            self.fail_start = False

    def check(self):
        return web.dispatch({"action": "pro3_check", "parameters": {"target": TARGET}})

    def apply(self, layout, plan=None, **changes):
        plan = plan or self.check()
        params = {"layout": layout, "review": plan["choices"][layout]["review"],
                  "target": TARGET, "confirm": True, **changes}
        return web.dispatch({"action": "pro3_apply", "parameters": params})

    def test_review_switch_persistence_and_offline_removal(self):
        before = self.check()
        self.manager.assert_not_called()
        self.assertFalse(self.target.exists())
        self.assertEqual(before["current"], "off")
        for layout in ("xinput", "switch"):
            self.assertIn("Home + B", before["choices"][layout]["summary"])
            self.assertIn("Home + X", before["choices"][layout]["summary"])
            result = self.apply(layout)
            self.assertEqual(result["current"], layout)
            self.assertTrue(result["running"])
            self.assertTrue(self.enabled)
            self.assertIn("WantedBy=default.target", self.target.read_text())
            self.assertIn(f"pro3 watch --port {PORT} --id {ID} --layout {layout}", self.target.read_text())
            self.assertEqual(self.check(), result)
        self.select.side_effect = ValueError("Disconnected")
        self.assertEqual(list(self.check()["choices"]), ["off"])
        self.assertEqual(self.apply("off")["current"], "off")
        self.assertFalse(self.target.exists() or self.enabled or self.active)

    def test_previous_preview_layout_is_removable_but_custom_units_are_not(self):
        self.apply("switch")
        current = self.target.read_text()
        self.assertIn("Description=PudgyPad Pro 3 on " + PORT, current)
        original = current.replace("# PudgyPad managed", "# Button Buddy managed").replace(
            "Description=PudgyPad ", "Description=Button Buddy ")
        self.target.write_text(original + "RestartSec=30\n")
        self.manager.reset_mock()
        with self.assertRaises(ValueError):
            self.check()
        self.manager.assert_not_called()
        self.target.write_text(original)
        self.select.side_effect = ValueError("Disconnected")
        self.assertEqual(self.check()["current"], "switch")
        self.apply("off")
        self.assertFalse(self.target.exists() or self.enabled or self.active)

    def test_mismatched_approval_or_inactive_session_refused(self):
        initial = self.check()
        with self.assertRaises(api.RequestError):
            self.apply("switch", initial, review=initial["choices"]["xinput"]["review"])
        with self.assertRaises(api.RequestError):
            self.apply("xinput", initial, confirm=False)
        with self.assertRaises(api.RequestError):
            self.apply("xinput", initial, command="ignore")
        self.device["gamepads"] = ["/dev/input/event22"]
        with self.assertRaisesRegex(api.RequestError, "changed"):
            self.apply("xinput", initial)
        session.desktop_problem.return_value = "Inactive"
        with self.assertRaisesRegex(api.RequestError, "Inactive"):
            self.apply("xinput", initial)
        self.manager.assert_not_called()

    def test_inactive_desktop_explains_local_login_before_probe_and_rechecks(self):
        session.desktop_problem.return_value = "This desktop is not in the foreground during Remote Desktop."
        status = self.check()
        self.assertIn("Remote Desktop", status["problem"])
        self.assertIn("Check again", status["problem"])
        self.assertFalse(status["needs_evdev"])
        self.assertFalse(status["choices"])
        self.deps.assert_not_called()
        self.probe.assert_not_called()
        session.desktop_problem.return_value = None
        self.assertEqual(set(self.check()["choices"]), {"xinput", "switch"})
        self.manager.assert_not_called()

    def test_inactive_desktop_keeps_saved_layout_visible_without_offering_changes(self):
        self.apply("xinput")
        self.manager.reset_mock()
        self.probe.reset_mock()
        session.desktop_problem.return_value = "Inactive"
        status = self.check()
        self.assertEqual(status["current"], "xinput")
        self.assertFalse(status["choices"])
        self.probe.assert_not_called()
        self.manager.assert_not_called()

    def test_rejected_targets_do_not_probe_unrelated_input(self):
        for wrong in ({"id": "2dc8:2031"}, {"id": "057e:2009"}, {"port": "1-11.3"},
                      {"name": "8BitDo Ultimate 2 Wireless Controller"},
                      {"gamepads": []}, {"gamepads": ["one", "two"]}):
            with self.subTest(wrong=wrong), patch.dict(self.device, wrong):
                self.assertFalse(self.check()["choices"])
        for target in ({"kind": "bluetooth", "address": "AA:BB:CC:DD:EE:FF", "adapter": "hci0"},
                       {**TARGET, "id": "057e:2009"}, {**TARGET, "port": "../1-1"}):
            with self.assertRaises(api.RequestError):
                web.dispatch({"action": "pro3_check", "parameters": {"target": target}})
        self.probe.assert_not_called()
        self.manager.assert_not_called()

    def test_tools_and_input_permissions_are_independent(self):
        self.deps.return_value = {"ready": False, "packages": ("python-evdev",)}
        self.assertTrue(self.check()["needs_evdev"])
        self.probe.assert_not_called()
        self.deps.return_value = {"ready": True}
        self.probe.side_effect = RuntimeError("No uinput access")
        status = self.check()
        self.assertIn("uinput", status["problem"])
        self.assertFalse(status["needs_evdev"])
        self.assertFalse(status["choices"])

    def test_other_missing_prerequisites_are_not_reported_as_evdev(self):
        self.deps.return_value = {"ready": False, "packages": ("glib2",), "summary": "Missing: gdbus"}
        status = self.check()
        self.assertFalse(status["needs_evdev"])
        self.assertIn("gdbus", status["problem"])
        self.probe.assert_not_called()

    def test_service_must_have_reported_a_live_pad_or_roll_back(self):
        self.fail_start = True
        with self.assertRaisesRegex(RuntimeError, "input busy"):
            self.apply("xinput")
        self.assertFalse(self.target.exists() or self.enabled)
        self.apply("switch")
        self.fail_start = True
        with self.assertRaisesRegex(RuntimeError, "Restored"):
            self.apply("xinput")
        self.assertEqual(pro3.saved(PORT, ID), "switch")
        self.assertTrue(self.check()["running"])

    def test_failed_reload_restores_disk_even_when_bus_stays_down(self):
        def fail(*args):
            self.show.side_effect = None
            self.show.return_value = None
            raise RuntimeError("Lost manager")
        self.manager.side_effect = fail
        with self.assertRaisesRegex(RuntimeError, "Lost manager"):
            self.apply("xinput")
        self.assertFalse(self.target.exists())
        self.show.side_effect = self.state
        self.target.write_text(pro3.unit_text(PORT, ID, "switch"))
        with self.assertRaisesRegex(RuntimeError, "Lost manager"):
            self.apply("xinput")
        self.assertEqual(pro3.saved(PORT, ID), "switch")

    def test_edited_units_and_dropins_are_untouched(self):
        self.apply("switch")
        plan = self.check()
        self.manager.reset_mock()
        self.show.side_effect = None
        self.show.return_value = {**self.state(self.target.name), "DropInPaths": "custom.conf"}
        with self.assertRaises(ValueError):
            self.apply("off", plan)
        self.target.write_text("custom")
        with self.assertRaises(ValueError):
            self.apply("xinput", plan)
        self.assertEqual(self.target.read_text(), "custom")
        self.manager.assert_not_called()

    def test_duplicate_operation_cannot_restart_a_service_twice(self):
        request = {"api_version": 1, "action": "pro3_apply", "parameters": {
            "target": TARGET, "layout": "switch", "confirm": True, "operation_id": str(uuid4()),
            "review": self.check()["choices"]["switch"]["review"]}}
        reply = web.respond(request)
        self.assertTrue(reply["ok"], reply)
        self.manager.reset_mock()
        self.assertEqual(web.respond(request), reply)
        self.manager.assert_not_called()

    def test_input_history_changes_when_layout_changes(self):
        target = {**TARGET, "key": PORT}
        self.apply("switch")
        verification.record(target, "input", "yes")
        self.assertFalse(verification.latest(target)["input"]["stale"])
        self.apply("xinput")
        self.assertTrue(verification.latest(target)["input"]["stale"])

    def test_login_waits_for_exact_connection_and_reopens_after_unplug(self):
        self.apply("xinput")
        self.mock(pro3.os, "geteuid", return_value=1000)
        self.mock(session, "update_environment")
        self.mock(pro3, "_notify")
        self.select.side_effect = [dict(self.device, id="2dc8:3109"), self.device, self.device]
        use = self.mock(pro3, "_connection", side_effect=[OSError("gone"), None])
        self.mock(pro3.time, "sleep", side_effect=[None, None, KeyboardInterrupt])
        with self.assertRaises(KeyboardInterrupt):
            pro3.watch(Namespace(port=PORT, id=ID, layout="xinput"))
        self.assertEqual(use.call_count, 2)
        use.assert_called_with("/dev/input/event8", PORT, ID, "xinput")

    def test_shortcuts_recheck_session_and_never_suspend_for_refresh(self):
        from src.button_buddy import cec
        run = self.mock(subprocess, "run")
        refresh = self.mock(display, "dpms_refresh")
        manual = self.mock(cec, "manual_refresh")
        launch = self.mock(steam, "big_picture")
        session.desktop_problem.return_value = "Inactive"
        self.assertFalse(pro3._action("suspend"))
        self.assertFalse(pro3._action("refresh"))
        session.desktop_problem.return_value = None
        self.assertTrue(pro3._action("home"))
        manual.assert_not_called()
        launch.assert_not_called()
        self.assertTrue(pro3._action("refresh"))
        manual.assert_called_once_with()
        launch.assert_called_once()
        refresh.assert_called_once_with(apply=True)
        run.assert_not_called()
        self.assertTrue(pro3._action("suspend"))
        run.assert_called_once_with(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)

    def test_button_test_requires_active_layout_and_live_shortcut_acknowledgement(self):
        self.pid = os.getpid()
        clock = self.mock(pro3_test, "_now", return_value=200.0)
        service = pro3_test.Window()
        peer = MagicMock()
        peer.__enter__.return_value = peer
        peer.getsockopt.return_value = pro3_test._CREDENTIALS.pack(self.pid, os.geteuid(), 0)
        peer.recv.side_effect = lambda size: service.respond(peer.sendall.call_args[0][0], True) or b""
        connect = self.mock(pro3_test.socket, "socket", return_value=peer)

        def request(review, **changes):
            return {"api_version": 1, "action": "pro3_test", "parameters": {
                "target": TARGET, "operation_id": str(uuid4()), "review": review, "confirm": True, **changes}}

        self.assertNotIn("test", self.check())
        self.assertFalse(web.respond(request("0" * 64))["ok"])
        connect.assert_not_called()
        check = self.apply("switch")
        self.assertFalse(check["test"]["ready"])
        initial = check["test_review"]
        self.manager.reset_mock()
        for changes in ({"confirm": False}, {"target": {**TARGET, "id": "2dc8:2031"}}, {"layout": "switch"},
                        {"target": {**TARGET, "port": "../1-1"}}):
            self.assertFalse(web.respond(request(initial, **changes))["ok"])
        self.assertFalse(web.respond(request(check["choices"]["switch"]["review"]))["ok"])
        with patch.object(session, "desktop_problem", return_value="Inactive"):
            self.assertFalse(web.respond(request(initial))["ok"])
        with patch.dict(self.device, gamepads=["/dev/input/event9"]):
            self.assertFalse(web.respond(request(initial))["ok"])
        with patch.object(peer, "recv", return_value=b""):
            self.assertNotIn("test", self.check())
            self.assertFalse(web.respond(request(initial))["ok"])
        self.assertEqual(service.until, 0)

        start = request(initial)
        response = web.respond(start)
        self.assertTrue(response["ok"], response)
        result = response["result"]
        self.assertEqual(result["test"], dict(ready=True, remaining=20, home=False, refresh=False, suspend=False))
        self.assertNotEqual(initial, result["test_review"])
        self.assertEqual(self.check()["test_review"], result["test_review"])
        self.assertFalse(web.respond(request(result["test_review"]))["ok"])
        with self.assertRaisesRegex(api.RequestError, "finishes"):
            self.apply("off")
        clock.return_value = 225
        self.assertEqual(web.respond(start), response)
        self.assertFalse(self.check()["test"]["ready"])
        self.assertFalse(web.respond(request(initial))["ok"])
        self.assertEqual(service.until, 220)
        self.assertEqual(pro3.saved(PORT, ID), "switch")
        self.manager.assert_not_called()
