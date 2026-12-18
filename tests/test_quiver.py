"""The Quiver helper only returns a single launch flag for a known project and input shape."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import browser_api, quiver, usb


PRESSES = [0, 1, 6, 4, 5, 9, 18, 19, 16, 17]
RECEIVER = {"id": "045e:028e", "name": "8BitDo Receiver", "gamepads": ["/dev/input/event12"],
            "drivers": ["xpad"]}
ALIAS = ("input:b0003v045Ep028Ee0120-e0,1,3,15,k130,131,133,134,136,137,13A,13B,13C,13D,13E,"
         "ra0,1,2,3,4,5,10,11,mlsf50,51,58,59,5A,60,w")


class QuiverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "com.quiverlauncher.app"
        self.data.mkdir()
        self.config = self.root / "Zelda64Recompiled"
        self.config.mkdir()
        self.node = self.root / "event12/device"
        self.node.mkdir(parents=True)
        (self.node / "modalias").write_text(ALIAS)
        (self.node / "name").write_text("Microsoft X-Box 360 pad")
        self.library = [{"slug": spec[0], "id": name} for name, spec in quiver.PROJECTS.items()]
        self.installs = {"zelda64": {"version": "v1.2.2"}, "banjo": {"version": "v1.0.2"}}
        self.save()
        for item in (patch.dict(os.environ, {"XDG_DATA_HOME": tmp.name, "XDG_CONFIG_HOME": tmp.name}),
                     patch.object(usb, "INPUT", self.root), patch.object(browser_api.os, "getuid", return_value=1000),
                     patch.object(browser_api.os, "geteuid", return_value=1000)):
            item.start()
            self.addCleanup(item.stop)
        devices = patch.object(usb, "discover", return_value=[RECEIVER])
        self.discover = devices.start()
        self.addCleanup(devices.stop)

    def save(self):
        (self.data / "library.json").write_text(json.dumps(self.library))
        (self.data / "installs.json").write_text(json.dumps(self.installs))

    def request(self, **params):
        return browser_api.respond({"api_version": 1, "action": "quiver_layout", "parameters": params})

    def test_read_only_and_on_demand(self):
        self.installs["zelda64"]["launch"] = {"command": "SECRET=private game-wrapper %command%"}
        self.save()
        (self.config / "general.json").write_text('{"analog_cam_mode":"On"}')
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        info = self.request(project="zelda64")["result"]
        self.assertTrue(info["ready"] and info["camera"] and info["existing"])
        self.assertEqual(info["options"], "")
        result = self.request(project="zelda64", inputs=PRESSES)
        self.assertTrue(result["ok"])
        self.assertNotIn("private", str(result))
        self.assertNotIn("operation", result)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_uses_digital_c_bindings_for_each_project(self):
        zelda = quiver.layout("zelda64", PRESSES)["options"]
        self.assertEqual(zelda, "SDL_GAMECONTROLLERCONFIG=030081b85e0400008e02000020010000,"
                         "PudgyPad-N64-zelda64,a:b0,x:b1,lefttrigger:+a2,leftshoulder:b4,"
                         "righttrigger:b5,start:b7,rightstick:-a4,rightshoulder:+a4,y:-a3,b:+a3,"
                         "back:b6,guide:b8,leftx:a0,lefty:a1,dpup:h0.1,dpright:h0.2,dpdown:h0.4,"
                         "dpleft:h0.8,platform:Linux,")
        banjo = quiver.layout("banjo", PRESSES)["options"]
        self.assertIn("rightstick:b4", banjo)
        self.assertIn("rightshoulder:-a4,leftshoulder:+a4", banjo)
        for flag in (zelda, banjo):
            self.assertNotIn("rightx:", flag)
            self.assertNotIn("righty:", flag)
            self.assertEqual(len(flag.split()), 1)

    def test_learns_adapter_instead_of_assuming_button_letters(self):
        flag = quiver.layout("zelda64", [1, 0, 8, 4, 7, 9, 2, 3, 10, 11])["options"]
        self.assertIn("a:b1,x:b0,lefttrigger:b6,leftshoulder:b4,righttrigger:+a5", flag)
        self.assertNotIn("back:b6", flag)
        self.assertIn("rightstick:b2,rightshoulder:b3,y:b9,b:b10", flag)

    def test_rejects_browser_commands_and_bad_samples_before_io(self):
        for params in ({"project": []}, {"project": "../file"}, {"project": "zelda64", "command": "foo"},
                       {"project": "banjo", "inputs": None}, {"project": "banjo", "inputs": []},
                       *({"project": "banjo", "inputs": [bad] + PRESSES[1:]}
                         for bad in (False, {}, 0.0, 1, 12, -1, 20, "b1"))):
            self.assertEqual(self.request(**params)["error"]["code"], "invalid_request")
        self.discover.assert_not_called()

    def test_removed_missing_and_ambiguous_installs(self):
        self.library[0]["removed"] = True
        self.save()
        self.assertFalse(quiver.layout("zelda64")["ready"])
        self.library.append(self.library[1])
        self.save()
        self.assertFalse(quiver.layout("banjo")["ready"])
        self.installs.clear()
        self.save()
        self.assertFalse(quiver.layout("banjo")["ready"])

    def test_wrong_version_wine_and_conflicts_have_only_manual_targets(self):
        for change in ({"version": "v2"}, {"wine": True}, {"launch": {"executable": "custom"}},
                       {"launch": {"command": "SDL_GAMECONTROLLERCONFIG=private"}}, {"launch": []}):
            self.installs["banjo"] = {"version": "1.0.2", **change}
            self.save()
            result = quiver.layout("banjo", PRESSES)
            self.assertFalse(result["ready"])
            self.assertFalse(result["options"])
            self.assertNotIn("private", str(result))
            self.assertEqual(len(result["steps"]), 10)

    def test_missing_malformed_and_oversized_data(self):
        path = self.data / "library.json"
        path.unlink()
        self.assertFalse(quiver.layout("zelda64")["ready"])
        for body in ("{", "{}", " " * 4194305):
            path.write_text(body)
            self.assertFalse(quiver.layout("zelda64")["ready"])

    def test_changed_zelda_controls_do_not_offer_incompatible_flags(self):
        (self.config / "controls.json").write_text('{"controller":{"B":[{"input_id":1,"input_type":3}]}}')
        self.assertFalse(quiver.layout("zelda64", PRESSES)["options"])
        self.assertTrue(quiver.layout("banjo", PRESSES)["options"])

    def test_no_guessing_from_an_xbox_id_or_stale_detection(self):
        self.assertTrue(quiver.layout("zelda64")["ready"])
        for pads in ([], [RECEIVER, RECEIVER], [dict(RECEIVER, name="Xbox 360")],
                     [dict(RECEIVER, drivers=["usbhid"])], [dict(RECEIVER, gamepads=[])],
                     [dict(RECEIVER, id="2dc8:310b")]):
            self.discover.return_value = pads
            self.assertFalse(quiver.layout("zelda64", PRESSES)["options"])
        self.discover.return_value = [RECEIVER]
        (self.node / "modalias").write_text(ALIAS.replace("133,", "132,133,"))
        self.assertFalse(quiver.layout("zelda64", PRESSES)["options"])
