"""Only currently connected Bluetooth game controllers enter the setup list."""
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
