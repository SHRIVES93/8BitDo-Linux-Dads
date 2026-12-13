"""Offline hardware reporting tests. The examples below are synthetic."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.button_buddy import hardware


def sample():
    report = hardware.draft("0.18.0-rc.1")
    report.update(controller="Test Pad", distribution="Sample OS", desktop="Plasma 6", mode="XInput",
                  session="wayland", connection="receiver", usb_path="hub", usb_id="1234:abcd", steam="native")
    report["trials"][0].update(receiver_link="pass", pc_wake="fallback-journal", tv_refresh="pass", audio="fail")
    return report


class FieldTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "private-report.json"

    def test_private_draft_does_not_overwrite_work(self):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            hardware.main(["new", self.path.as_posix()])
            data = self.path.read_bytes()
            self.assertEqual(self.path.stat().st_mode & 0o077, 0)
            self.assertEqual(json.loads(data), hardware.draft((hardware.ROOT / "VERSION").read_text().strip()))
            with self.assertRaises(SystemExit):
                hardware.main(["new", self.path.as_posix()])
            self.assertEqual(self.path.read_bytes(), data)

    def test_trial_results_stay_separate(self):
        self.path.write_text(json.dumps(dict(sample(), firmware="2.1", driver="xpad")))
        out = StringIO()
        with redirect_stdout(out):
            hardware.main(["matrix", str(self.path)])
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("pass | fallback-journal | untested | pass | fail", lines[2])
        self.assertIn("FW 2.1", lines[2])
        self.assertIn("xpad", lines[2])
        self.assertNotIn("pass", lines[3])
        self.assertNotIn("private-report", out.getvalue())

    def test_link_alone_is_never_journal_evidence(self):
        data = sample()
        data["trials"][0]["pc_wake"] = "pass"
        with self.assertRaisesRegex(ValueError, "pc_wake"):
            hardware.validate(data)
        data["trials"][0]["pc_wake"] = "uncertain"
        self.assertIs(hardware.validate(data), data)

    def test_reject_empty_and_partial_trials(self):
        data = sample()
        data["trials"] = hardware.draft("")["trials"]
        with self.assertRaisesRegex(ValueError, "observation"):
            hardware.validate(data)
        del data["trials"][1]["tv_refresh"]
        with self.assertRaisesRegex(ValueError, "trial 2"):
            hardware.validate(data)

    def test_bluetooth_and_no_steam(self):
        data = sample()
        data.update(connection="bluetooth", usb_path="none", usb_id=None, steam="absent")
        with self.assertRaisesRegex(ValueError, "receiver link"):
            hardware.validate(data)
        data["trials"][0]["receiver_link"] = "untested"
        self.assertIs(hardware.validate(data), data)
        data["trials"][0]["steam_input"] = "pass"
        with self.assertRaisesRegex(ValueError, "without Steam"):
            hardware.validate(data)

    def test_unknown_fields_bad_ids_and_private_labels_are_rejected(self):
        for field, value in (("address", "anything"), ("usb_id", "xx:yy"),
                             ("driver", "127.0.0.1"), ("controller", "AA:BB:CC:DD:EE:FF"),
                             ("controller", "AA-BB-CC-DD-EE-FF"), ("mode", "Pad | fabricated"),
                             ("mode", "Pad\nnew row"), ("session", [])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                hardware.validate(dict(sample(), **{field: value}))

    def test_invalid_input_is_never_echoed(self):
        for raw in ('{"a":"secret","a":"secret"}', '{"secret"', "secret" * 2000):
            self.path.write_text(raw)
            out = StringIO()
            with redirect_stdout(out), redirect_stderr(out), self.assertRaises(SystemExit):
                hardware.main(["matrix", str(self.path)])
            self.assertNotIn("secret", out.getvalue())
            self.assertNotIn("private-report", out.getvalue())


class CompatibilityTests(unittest.TestCase):
    def test_packaged_catalog_matches_documentation(self):
        with redirect_stdout(StringIO()) as out:
            hardware.main(["list"])
        self.assertIn(out.getvalue().strip(), (hardware.ROOT / "docs/controllers/README.md").read_text())
        self.assertIn("2dc8:2031", out.getvalue())

    def test_unknown_and_ambiguous_usb_modes(self):
        from src.button_buddy.compatibility import lookup
        self.assertIn("No field report", lookup("2dc8:0000"))
        self.assertIn("PC wake — Unverified", lookup("2DC8:2031"))
        self.assertIn("No wake reported", lookup("2dc8:3109"))
