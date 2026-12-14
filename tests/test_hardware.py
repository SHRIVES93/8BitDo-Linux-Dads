"""Offline hardware reporting tests. The examples below are synthetic."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.button_buddy import cli, hardware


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


class PowerOnCommandTests(unittest.TestCase):
    def test_unknown_hardware_reports_success_without_changing_anything(self):
        assessment = hardware.power_on.report(identity={})
        with patch.object(hardware.power_on, "report", return_value=assessment) as report, \
                patch("subprocess.run") as run, patch("subprocess.Popen") as popen, \
                patch("builtins.open") as opened, redirect_stdout(StringIO()) as out, \
                patch("sys.argv", ["button-buddy", "hardware", "power-on", "--json"]):
            self.assertEqual(cli.main(), 0)
        self.assertEqual(json.loads(out.getvalue()), assessment)
        self.assertEqual(assessment["status"], "unknown")
        self.assertEqual(assessment["receiver"], "unverified")
        report.assert_called_once_with()
        run.assert_not_called()
        popen.assert_not_called()
        opened.assert_not_called()

    def test_text_keeps_manufacturer_evidence_and_bios_details(self):
        assessment = hardware.power_on.report(identity={"board_vendor": "Fixture Manufacturer",
                                                        "board_name": "Fixture Board",
                                                        "bios_version": "F1"})
        assessment.update(status="documented", title="Motherboard support documented",
                          settings=["Fixture firmware menu: enable USB power-on."],
                          sources=[{"title": "Fixture manufacturer manual",
                                    "url": "https://example.invalid/manual"}])
        with patch.object(hardware.power_on, "report", return_value=assessment), redirect_stdout(StringIO()) as out:
            hardware.main(["power-on"])
        text = out.getvalue()
        for value in ("Fixture Board", "F1", "Motherboard support documented",
                      "Fixture firmware menu", "https://example.invalid/manual"):
            self.assertIn(value, text)
        self.assertEqual(assessment["firmware_settings"], "not_checked")
        self.assertEqual(assessment["receiver"], "unverified")

    def test_field_report_draft_still_does_not_collect_hardware(self):
        with TemporaryDirectory() as temporary, \
                patch.object(hardware.power_on, "report") as report, redirect_stdout(StringIO()):
            hardware.main(["new", str(Path(temporary) / "report.json")])
            report.assert_not_called()
