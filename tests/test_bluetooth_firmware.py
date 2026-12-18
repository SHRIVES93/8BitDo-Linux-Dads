"""Synthetic BlueZ objects only. Do not scan or contact actual controllers."""
import json
import unittest
from unittest.mock import patch

from src.button_buddy import bluetooth


BINDING = {"kind": "bluetooth", "adapter": "hci1", "address": "AA:BB:CC:DD:EE:FF"}
RADIO = "/org/bluez/hci1"
PAD = RADIO + "/dev_AA_BB_CC_DD_EE_FF"
INFO = PAD + "/service0012"
REV = INFO + "/char0013"
SERVICE = "org.bluez.GattService1"
CHAR = "org.bluez.GattCharacteristic1"


def objects():
    return {
        PAD: {bluetooth.DEVICE: {
            "Address": {"type": "s", "data": BINDING["address"]},
            "Adapter": {"type": "o", "data": RADIO},
            "Appearance": {"type": "q", "data": 0x03c4},
            **{k: {"type": "b", "data": True}
               for k in ("Connected", "Paired", "Trusted", "ServicesResolved")},
        }},
        INFO: {SERVICE: {
            "UUID": {"type": "s", "data": "0000180a-0000-1000-8000-00805f9b34fb"},
            "Device": {"type": "o", "data": PAD},
        }},
        REV: {CHAR: {
            "UUID": {"type": "s", "data": "00002a26-0000-1000-8000-00805f9b34fb"},
            "Service": {"type": "o", "data": INFO},
            "Flags": {"type": "as", "data": ["read"]},
            "Value": {"type": "ay", "data": list(b"old.1")},
        }},
    }


def snapshot(tree):
    return json.dumps({"type": "a{oa{sa{sv}}}", "data": [tree]})


def reply(raw):
    return json.dumps({"type": "ay", "data": [list(raw)]})


class BluetoothFirmwareTests(unittest.TestCase):
    def setUp(self):
        mock = patch.object(bluetooth, "_run")
        self.run = mock.start()
        self.addCleanup(mock.stop)

    def test_only_requested_device_and_live_firmware_value(self):
        tree = objects()
        tree.update({p.replace("hci1", "hci0"): props for p, props in objects().items()})
        self.run.side_effect = [snapshot(tree), reply(b" v2.02-beta+1\0"), snapshot(tree)]
        self.assertEqual(bluetooth.firmware_revision(BINDING), "v2.02-beta+1")
        first, read, last = self.run.call_args_list
        self.assertEqual(first.args[-3:], ("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects"))
        self.assertEqual(read.args[-5:], (REV, CHAR, "ReadValue", "a{sv}", "0"))
        self.assertEqual(first, last)
        self.assertLessEqual(sum(c.kwargs["timeout"] for c in self.run.call_args_list), 4)

    def test_invalid_or_non_bluetooth_binding_never_contacts_bluez(self):
        for binding in (None, {}, dict(BINDING, kind="usb"), dict(BINDING, address="bad"),
                        dict(BINDING, adapter="hci1/other"), dict(BINDING, adapter=None)):
            self.assertIsNone(bluetooth.firmware_revision(binding))
        self.run.assert_not_called()

    def test_require_exact_connected_trusted_gamepad_and_firmware_on_its_service(self):
        for path, interface, key, value in (
            *((PAD, bluetooth.DEVICE, k, False) for k in ("Connected", "Paired", "Trusted", "ServicesResolved")),
            (PAD, bluetooth.DEVICE, "Appearance", 0x03c1),
            (PAD, bluetooth.DEVICE, "Address", "11:22:33:44:55:66"),
            (PAD, bluetooth.DEVICE, "Adapter", "/org/bluez/hci0"),
            (INFO, SERVICE, "Device", PAD + "00"),
            (INFO, SERVICE, "UUID", "0000180f-0000-1000-8000-00805f9b34fb"),
            (REV, CHAR, "UUID", "00002a27-0000-1000-8000-00805f9b34fb"),
            (REV, CHAR, "Service", INFO + "1"),
            (REV, CHAR, "Flags", ["write"]),
        ):
            with self.subTest(key=key):
                tree = objects()
                tree[path][interface][key]["data"] = value
                self.run.side_effect = [snapshot(tree)]
                self.assertIsNone(bluetooth.firmware_revision(BINDING))

    def test_duplicate_service_or_characteristic_is_ambiguous(self):
        for path in (INFO, REV):
            tree = objects()
            tree[path + "1"] = tree[path]
            self.run.side_effect = [snapshot(tree)]
            self.assertIsNone(bluetooth.firmware_revision(BINDING))

    def test_missing_services_timeout_disconnection_or_unexpected_reply(self):
        before = snapshot(objects())
        for responses in ([RuntimeError("unavailable")], ["bad JSON"], [snapshot({})],
                          [before, RuntimeError("timeout")], [before, "{}"],
                          [before, reply(b"v1.0"), snapshot({})]):
            self.run.side_effect = responses
            self.assertIsNone(bluetooth.firmware_revision(BINDING))

    def test_reject_control_codes_unexpected_types_and_oversized_values(self):
        for raw in (b"", b"none", b"v0.00", b"2.0\n", b"v1\0.2", b"2\xff", b"<b>1</b>", [300],
                    [True], ["1"], b"1" * 65):
            self.run.side_effect = [snapshot(objects()), reply(raw)]
            self.assertIsNone(bluetooth.firmware_revision(BINDING))
