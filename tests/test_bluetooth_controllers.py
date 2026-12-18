"""Only currently connected Bluetooth game controllers enter the setup list."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import bluetooth


class ConnectedControllers(unittest.TestCase):
    def setUp(self):
        self.paths = [f"/org/bluez/hci{i}/dev_AA_BB_CC_DD_EE_0{i}" for i in range(3)]
        self.devices = {
            path: {"name": "Controller", "address": f"AA:BB:CC:DD:EE:0{i}", "connected": True,
                   "paired": True, "trusted": False} for i, path in enumerate(self.paths)}
        self.properties = {path: {"Icon": "input-gaming", "Connected": True} for path in self.paths}

        def properties(path, interface, *keys):
            try:
                return {key: self.properties[path][key] for key in keys}
            except KeyError as exc:
                raise RuntimeError("Optional property unavailable") from exc

        for target, replacement in (("_paths", lambda: self.paths),
                                    ("_device", lambda path: self.devices[path]), ("_properties", properties)):
            item = patch.object(bluetooth, target, side_effect=replacement)
            item.start()
            self.addCleanup(item.stop)
        adapters = patch.object(bluetooth, "_usb_adapter", return_value={})
        adapters.start()
        self.addCleanup(adapters.stop)

    def test_reads_every_adapter_and_excludes_cached_disconnected_devices(self):
        self.devices[self.paths[1]]["connected"] = False
        result = bluetooth.connected_controllers()
        self.assertEqual([device["adapter"] for device in result], ["hci0", "hci2"])

    def test_controller_classes_and_le_appearance_do_not_require_icon(self):
        self.properties[self.paths[0]] = {"Class": 0x2508, "Connected": True}
        self.properties[self.paths[1]] = {"Class": 0x25c4, "Connected": True}
        self.properties[self.paths[2]] = {"Appearance": 0x03c4, "Connected": True}
        self.assertEqual(len(bluetooth.connected_controllers()), 3)

    def test_name_and_generic_hid_cannot_mislabel_keyboards_or_other_devices(self):
        for path in self.paths:
            self.devices[path]["name"] = "8BitDo game controller"
        self.properties[self.paths[0]] = {"Icon": "input-keyboard", "Class": 0x2540, "Connected": True}
        self.properties[self.paths[1]] = {"Class": 0x2580, "Connected": True}
        self.properties[self.paths[2]] = {"Appearance": 0x03c0, "Connected": True}
        self.assertEqual(bluetooth.connected_controllers(), [])

    def test_disconnection_during_category_read_is_not_reported_connected(self):
        for path in self.paths:
            self.properties[path]["Connected"] = False
        self.assertEqual(bluetooth.connected_controllers(), [])

    def test_wake_permission_is_optional_and_only_boolean_values_are_usable(self):
        self.properties[self.paths[0]]["WakeAllowed"] = False
        self.properties[self.paths[1]]["WakeAllowed"] = True
        for value in (None, "false", 1):
            with self.subTest(value=value):
                if value is not None:
                    self.properties[self.paths[2]]["WakeAllowed"] = value
                devices = bluetooth.connected_controllers()
                self.assertEqual([item["wake_allowed"] for item in devices], [False, True, None])

    def test_connected_controller_carries_its_own_usb_adapter_mapping(self):
        with patch.object(bluetooth, "_usb_adapter", side_effect=lambda name:
                          {"usb_port": "1-8", "usb_id": "0bda:8771"} if name == "hci1" else {}):
            devices = bluetooth.connected_controllers()
        self.assertNotIn("usb_port", devices[0])
        self.assertEqual(devices[1]["adapter"], "hci1")
        self.assertEqual(devices[1]["usb_port"], "1-8")
        self.assertEqual(devices[1]["usb_id"], "0bda:8771")
        self.assertNotIn("usb_port", devices[2])


class UsbAdapterMapping(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.adapters = self.root / "class/bluetooth"
        self.adapters.mkdir(parents=True)
        patcher = patch.object(bluetooth, "ADAPTERS", self.adapters)
        patcher.start()
        self.addCleanup(patcher.stop)

    def attach(self, adapter, target):
        path = self.adapters / adapter
        path.mkdir()
        (path / "device").symlink_to(target)

    def test_two_radios_follow_sysfs_paths_not_names_or_positions(self):
        for adapter, port, identity in (("hci0", "2-4.1", "8087:0026"), ("hci1", "1-8", "0bda:8771")):
            path = self.root / "devices" / port
            interface = path / (port + ":1.0")
            interface.mkdir(parents=True)
            vendor, product = identity.split(":")
            (path / "idVendor").write_text(vendor)
            (path / "idProduct").write_text(product)
            self.attach(adapter, interface)
        self.assertEqual(bluetooth._usb_adapter("hci0"), {"usb_port": "2-4.1", "usb_id": "8087:0026"})
        self.assertEqual(bluetooth._usb_adapter("hci1"), {"usb_port": "1-8", "usb_id": "0bda:8771"})

    def test_non_usb_missing_and_invalid_adapter_paths_do_not_guess(self):
        platform = self.root / "devices/platform/radio"
        platform.mkdir(parents=True)
        self.attach("hci0", platform)
        self.attach("hci1", self.root / "disconnected")
        for name in ("hci0", "hci1", "hci2", "../../devices", "hci0/../hci1"):
            with self.subTest(adapter=name):
                self.assertEqual(bluetooth._usb_adapter(name), {})
