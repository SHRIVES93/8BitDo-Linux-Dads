"""Read-only firmware checks using fake USB files and provider output."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import bluetooth, browser_api, controller_profiles, firmware, usb


USB = {"kind": "usb", "port": "1-2.3", "id": "2dc8:6002"}
PAD = {"kind": "bluetooth", "adapter": "hci0", "address": "AA:BB:CC:DD:EE:FF"}
DEVICE = {"Plugin": "ebitdo", "Protocols": ["com.8bitdo"], "Flags": ["updatable"],
          "Guid": ["a9a82ee0-7fdc-5d80-bd73-6b39f7a4f061"], "Version": "1.04",
          "VersionBootloader": "9.20", "Releases": [{"Version": "5.00"}],
          "Serial": "private"}
PROFILE = {"id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "binding": USB}


class FirmwareTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        override = patch.object(usb, "USB", self.root)
        override.start()
        self.addCleanup(override.stop)
        self.pad = self.add_device(USB["port"])

    def add_device(self, port):
        node = self.root / port
        node.mkdir()
        for key, value in (("idVendor", "2dc8"), ("idProduct", "6002"),
                           ("devnum", "8"), ("bcdDevice", "9876")):
            (node / key).write_text(value + "\n", encoding="ascii")
        return node

    def test_only_the_installed_version_is_returned(self):
        with patch.object(firmware.shutil, "which", return_value="/usr/bin/fwupdmgr"), \
                patch.object(subprocess, "run") as run:
            run.return_value.stdout = json.dumps({"Devices": [DEVICE, {"Version": "9.99"}]}).encode()
            self.assertEqual(firmware.check(USB), {"status": "reported", "version": "1.04", "source": "fwupd"})
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0][:3], ["/usr/bin/fwupdmgr", "get-devices", "--json"])
            self.assertIn("--no-authenticate", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
            self.assertLessEqual(run.call_args.kwargs["timeout"], 8)

    def test_exact_usb_instance_without_serial(self):
        entry = dict(DEVICE, Guid=[], InstanceIds=["USB\\VID_2DC8&PID_6002"])
        self.assertEqual(firmware._version(USB["id"], [entry]), "1.04")

    def test_no_guesses_from_releases_usb_revision_or_similar_devices(self):
        for changes in ({"Guid": []}, {"Guid": DEVICE["Guid"][0]}, {"Plugin": "other"},
                        {"Flags": ["is-bootloader"]}, {"Flags": ["unreachable"]},
                        {"Flags": ["emulated"]}, {"Protocols": ["usb"]}, {"Version": None},
                        {"Version": "1.06\nprivate"}, {"Version": "0.00"}, {"Version": 104}):
            with self.subTest(change=changes), patch.object(firmware, "_devices", return_value=[dict(DEVICE, **changes)]):
                self.assertEqual(firmware.check(USB), {"status": "unavailable", "version": None, "source": None})
        self.assertIsNone(firmware._version(USB["id"], [DEVICE, DEVICE]))

    def test_missing_malformed_or_timed_out_provider(self):
        with patch.object(firmware.shutil, "which", return_value=None):
            self.assertIsNone(firmware.check(USB)["version"])
        with patch.object(firmware.shutil, "which", return_value="/usr/bin/fwupdmgr"), patch.object(subprocess, "run") as run:
            for payload in (b"{", b"null", b'{"Devices": 1}', b'{"Devices":[false]}'):
                run.return_value.stdout = payload
                self.assertIsNone(firmware.check(USB)["version"])
            run.side_effect = subprocess.TimeoutExpired("fwupdmgr", 6)
            self.assertIsNone(firmware.check(USB)["version"])

    def test_duplicate_different_port_and_changed_usb_devices(self):
        with patch.object(firmware, "_devices") as read:
            self.assertEqual(firmware.check(None)["status"], "unlinked")
            self.assertEqual(firmware.check(dict(USB, port="2-1"))["status"], "disconnected")
            self.assertEqual(firmware.check(dict(USB, id="2dc8:6003"))["status"], "disconnected")
            self.add_device("2-1")
            self.assertEqual(firmware.check(USB)["status"], "ambiguous")
            read.assert_not_called()

    def test_replug_during_check_discards_version(self):
        def replug():
            (self.pad / "devnum").write_text("9\n", encoding="ascii")
            return [DEVICE]

        with patch.object(firmware, "_devices", side_effect=replug):
            self.assertEqual(firmware.check(USB), {"status": "changed", "version": None, "source": None})

    def test_direct_bluetooth_does_not_query_the_usb_radio(self):
        with patch.object(bluetooth, "firmware_revision", return_value="v1.02") as reader, \
                patch.object(firmware, "_devices") as usb_reader:
            self.assertEqual(firmware.check(PAD), {"status": "reported", "version": "v1.02", "source": "bluetooth"})
            reader.assert_called_once_with(PAD)
            usb_reader.assert_not_called()

    def test_api_uses_only_current_profile_and_rechecks_it(self):
        params = {"id": PROFILE["id"], "revision": "a" * 64}

        def request(**changes):
            return browser_api.respond({"api_version": 1, "action": "firmware_check", "parameters": {**params, **changes}})

        before = ([PROFILE], params["revision"])
        with patch.object(browser_api, "_normal_user"), patch.object(controller_profiles, "snapshot", return_value=before) as snap, \
                patch.object(firmware, "check", return_value={"status": "unavailable"}) as read:
            for extra in ({"target": PAD}, {"operation_id": PROFILE["id"]}, {"id": "invalid"}, {"url": "https://example.com"}):
                self.assertEqual(request(**extra)["error"]["code"], "invalid_request")
            self.assertEqual(request(revision="b" * 64)["error"]["code"], "settings_conflict")
            read.assert_not_called()
            self.assertTrue(request()["ok"])
            read.assert_called_once_with(USB)
            snap.side_effect = [before, ([], "f" * 64)]
            self.assertEqual(request()["error"]["code"], "settings_conflict")
