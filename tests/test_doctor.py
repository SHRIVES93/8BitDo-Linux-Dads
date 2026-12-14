"""Exercise the support report without accessing a user's hardware or services."""
from contextlib import ExitStack, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import cli, doctor


class DoctorTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.release = home / "os-release"
        self.release.write_text('ID=cachyos\nPRETTY_NAME="PrivateDesktop"\n')
        self.hook = home / "hook"
        stack.enter_context(patch.object(doctor, "OS_RELEASE", self.release))
        stack.enter_context(patch.object(doctor.session, "STEAM_HOOK", self.hook))
        stack.enter_context(patch.dict(os.environ, {
            "XDG_CURRENT_DESKTOP": "KDE", "KDE_SESSION_VERSION": "6",
            "XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "PrivateDesktop",
        }, clear=True))
        self.settings = stack.enter_context(patch.object(doctor.config, "load", return_value={
            "OPEN_STEAM_BIG_PICTURE": "1", "STEAM_CLIENT": "auto"}))
        self.tools = {"kscreen-doctor", "busctl", "bluetoothctl", "flatpak"}
        stack.enter_context(patch("shutil.which", side_effect=lambda command: command in self.tools))
        self.devices = stack.enter_context(patch.object(doctor.usb, "discover", return_value=[{
            "name": "PrivateDesktop", "id": "2dc8:3109", "port": "1-2", "gamepads": ["private/input"],
            "drivers": ["xpad", "PrivateDesktop"], "wakeup": "unavailable",
        }]))
        self.run = stack.enter_context(patch("subprocess.run", side_effect=self.invoke))
        self.decky = stack.enter_context(patch.object(doctor.decky, "report", return_value={
            "loader": "missing", "plugin": "missing", "plugin_version": None}))
        self.power_on = stack.enter_context(patch.object(doctor.power_on, "report",
                                                        return_value=doctor.power_on.report(identity={})))

    def invoke(self, args, **options):
        self.assertEqual(options["stdin"], subprocess.DEVNULL)
        self.assertEqual(options["stderr"], subprocess.DEVNULL)
        self.assertLessEqual(options["timeout"], 3)
        if args[:3] == ("flatpak", "info", "--show-ref"):
            output = "app/com.valvesoftware.Steam/PrivateDesktop/stable"
        else:
            self.assertEqual(args[0], "systemctl")
            self.assertIn("show", args)
            output = "Private=PrivateDesktop\nActiveState=active\nUnitFileState=enabled"
        return subprocess.CompletedProcess(args, 0, output, "PrivateDesktop")

    def read(self, *args):
        with patch("sys.argv", ["button-buddy", "doctor", *args]), redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(), 0)
        self.assertNotIn("PrivateDesktop", out.getvalue())
        self.assertNotIn("private/input", out.getvalue())
        return out.getvalue()

    def test_plasma_report_in_both_formats(self):
        result = json.loads(self.read("--json"))
        self.assertEqual(result["schema"], 1)
        self.assertEqual(result["desktop"], "Plasma")
        self.assertEqual(result["distribution"], "cachyos")
        self.assertEqual(result["guidance"], [])
        self.assertEqual(result["listener"], "active")
        self.assertTrue(result["flatpak_steam"])
        self.assertFalse(result["native_steam"])
        self.assertEqual(result["usb"], [{"id": "2dc8:3109", "port": "1-2", "xpad": True,
                                          "gamepad": True, "wake": "unavailable"}])
        self.assertIn("wake policy unavailable", self.read())
        self.assertEqual(result["decky"]["loader"], "missing")
        self.assertIn("Optional", self.read())
        self.assertEqual(result["power_on"], self.power_on.return_value)

    def test_enabled_linux_wake_does_not_override_shutdown_assessment(self):
        self.devices.return_value[0]["wakeup"] = "enabled"
        for status in ("documented", "unsupported", "unknown"):
            with self.subTest(status=status):
                self.power_on.return_value["status"] = status
                self.power_on.reset_mock()
                result = json.loads(self.read("--json"))
                self.assertEqual(result["schema"], 1)
                self.assertEqual(result["usb"][0]["wake"], "enabled")
                self.assertEqual(result["power_on"]["status"], status)
                self.assertEqual(result["power_on"]["firmware_settings"], "not_checked")
                self.assertEqual(result["power_on"]["receiver"], "unverified")
                self.assertEqual(result["guidance"], [])
                self.power_on.assert_called_once_with()

    def test_companion_can_skip_its_own_optional_loader_probe(self):
        result = doctor.report(include_decky=False)
        self.assertNotIn("decky", result)
        self.assertEqual(result["power_on"], self.power_on.return_value)
        self.decky.assert_not_called()

    def test_diagnostics_reuse_collected_user_services_including_unknown(self):
        units = {doctor.reconnect.UNIT: {},
                 doctor.session.UNIT: {"LoadState": "not-found"}}
        with patch.object(doctor.systemd, "unit_state", return_value={"ActiveState": "active"}) as probe:
            result = doctor.report(include_decky=False, user_units=units)
        self.assertEqual(result["watcher"], "unknown")
        self.assertEqual(result["listener"], "missing")
        probe.assert_called_once_with("bluetooth.service", user=False,
                                      properties=("LoadState", "ActiveState", "UnitFileState"))

    def test_nonzero_missing_unit_is_not_an_unavailable_manager(self):
        self.run.side_effect = None
        for code in (1, 4):
            with self.subTest(code=code):
                self.run.return_value = subprocess.CompletedProcess([], code, "LoadState=not-found\n", "")
                result = doctor.report(include_decky=False)
                self.assertEqual(result["bluez"], "missing")
                self.assertEqual(result["listener"], "missing")
                self.assertNotIn("Check the systemd user manager", " ".join(result["guidance"]))

    def test_non_plasma_desktop_skips_kscreen_advice(self):
        os.environ["XDG_CURRENT_DESKTOP"] = "ubuntu:GNOME"
        self.release.write_text('ID=ubuntu\nVERSION_ID="24.04"\n')
        self.devices.return_value = []
        self.tools.clear()
        result = json.loads(self.read("--json"))
        self.assertEqual(result["distribution"], "ubuntu 24.04")
        self.assertEqual(result["desktop"], "GNOME")
        self.assertEqual(result["usb"], [])
        tips = " ".join(result["guidance"])
        self.assertIn("Plasma Wayland", tips)
        self.assertNotIn("--features display", tips)
        self.assertIn("--features bluetooth", tips)
        self.assertIn("--with-steam", tips)

    def test_hook_warning_respects_user_settings(self):
        self.hook.write_text("PrivateDesktop")
        self.hook.chmod(0o700)
        self.assertIn("OPEN_STEAM_BIG_PICTURE=0", self.read())
        self.settings.return_value["OPEN_STEAM_BIG_PICTURE"] = "0"
        self.assertNotIn("duplicate", self.read())

    def test_unavailable_probes_are_distinct_from_absent_devices(self):
        self.devices.side_effect = RuntimeError("PrivateDesktop")
        self.settings.side_effect = ValueError("PrivateDesktop")
        self.run.side_effect = subprocess.TimeoutExpired("PrivateDesktop", 3)
        self.release.write_text("ID=PrivateDesktop\n")
        os.environ["XDG_SESSION_TYPE"] = "PrivateDesktop"
        result = json.loads(self.read("--json"))
        self.assertIsNone(result["usb"])
        self.assertIsNone(result["flatpak_steam"])
        self.assertIsNone(result["big_picture"])
        self.assertEqual(result["listener"], "unknown")
        self.assertIn("sysfs", self.read())

    def test_missing_kscreen_and_service_with_native_steam(self):
        self.tools.remove("kscreen-doctor")
        self.tools.remove("flatpak")
        self.tools.add("steam")
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 0, "LoadState=not-found", "")
        self.devices.return_value[0]["gamepads"] = []
        result = json.loads(self.read("--json"))
        self.assertTrue(result["native_steam"])
        self.assertEqual(result["bluez"], "missing")
        self.assertEqual(result["listener"], "missing")
        tips = " ".join(result["guidance"])
        self.assertIn("--features display", tips)
        self.assertIn("without gamepad input", tips)
        self.assertNotIn("--with-steam", tips)

    def test_kde_x11_does_not_promise_tv_refresh(self):
        os.environ["XDG_SESSION_TYPE"] = "x11"
        os.environ.pop("WAYLAND_DISPLAY")
        self.release.write_text("ID=fedora\nVERSION_ID=45\n")
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 0, "ActiveState=active\nUnitFileState=disabled", "")
        result = json.loads(self.read("--json"))
        self.assertEqual(result["session"], "x11")
        self.assertEqual(result["distribution"], "fedora 45")
        self.assertEqual(result["listener"], "active, disabled at login")
        self.assertIn("Plasma Wayland", " ".join(result["guidance"]))


class RepairTests(unittest.TestCase):
    def test_repairs_prioritize_tools_and_actual_8bitdo_inputs(self):
        from src.button_buddy.doctor import repairs
        data = dict(desktop="Plasma", session="wayland", kscreen=False, bluetoothctl=False,
                    usb=[dict(id="28de:1304", gamepad=True, wake="enabled")],
                    watcher="failed", big_picture=True, steam_hook=True, listener="inactive")
        self.assertEqual([v for _, v in repairs(data)], ["display", "USB & receiver", "bluetooth", "After resume"])
        data.update(usb=[dict(id="2dc8:2031", gamepad=True, wake="unavailable")], kscreen=True, steam_hook=False)
        self.assertEqual([v for _, v in repairs(data)], ["Home", "After resume", "USB & receiver"])
        data.update(watcher="active", listener="active")
        self.assertEqual([v for _, v in repairs(data)], ["USB & receiver"])
        data.update(desktop="GNOME", watcher="failed")
        self.assertNotIn("Home", [v for _, v in repairs(data)])
