"""Exercise both guide inputs offline, including untrusted issue text."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from src.button_buddy import ROOT, hardware


def issue(model="8BitDo Pro 3", connection="2.4 GHz receiver", details=""):
    body = (f"### Controller model for verification\n\n{model}\n\n"
            f"### Connection to test\n\n{connection}\n\n### Details\n\n{details}")
    return {"issue": {"number": 42, "body": body}}


class ControllerGuideTests(unittest.TestCase):
    def generate(self, data, option="--event", *, invalid=False):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "private-location.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", "tools/controller_guide.py", option, str(path)],
                                    cwd=ROOT, capture_output=True, text=True, timeout=10)
        if invalid:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr.strip())
            self.assertNotRegex(result.stderr, "Traceback|private-location|secret")
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def assert_pro3_guide(self, text):
        for image in ("controllers/pro-3.png", "guides/pro3-views.png"):
            self.assertRegex(text, r"https://(?:raw\.githubusercontent\.com|github\.com)/"
                             r"SHRIVES93/pudgypad/(?:blob/|raw/)?main/assets/" + image.replace(".", r"\."))
        self.assertIn("https://github.com/SHRIVES93/pudgypad/blob/main/docs/wake.md", text)
        self.assertIn("PudgyPad Pro 3", text)
        self.assertIn("pudgypad pro3 disable", text)
        self.assertIn("https://github.com/SHRIVES93/pudgypad/blob/main/docs/controllers/README.md#add-your-controller", text)
        self.assertNotRegex(text, r"\(\.\.?/")
        self.assertIn("Home + X", text)
        self.assertIn("Unverified", text)
        self.assertRegex(text, r"\|[^\n]*Trial 1[^\n]*\|[^\n]*Trial 2[^\n]*\|")

    def test_receiver_guide_uses_only_the_requested_fields(self):
        text = self.generate(issue(details="secret @person ![bad](https://example.org) 192.168.50.2"))
        self.assert_pro3_guide(text)
        self.assertIn("https://github.com/SHRIVES93/pudgypad/issues/42", text)
        self.assertNotRegex(text, r"secret|@person|example\.org|192\.168")

    def test_shortcuts_are_specific_to_the_pro3_receiver(self):
        for model, link in (("8BitDo Pro 3", "Bluetooth"), ("8BitDo Pro 3", "USB cable"),
                            ("8BitDo Ultimate 2 Wireless Controller", "2.4 GHz receiver")):
            with self.subTest(model=model, link=link):
                text = self.generate(issue(model, link))
                self.assertIn("Unverified", text)
                self.assertNotRegex(text, r"Home \+ [BX]|pro3-views\.png")

    def test_unknown_model_retains_plain_label_without_guessing_a_photo(self):
        text = self.generate(issue("Test Pad 123"))
        self.assertIn("Test Pad 123", text)
        self.assertNotRegex(text, r"!\[|<img|Home \+ [BX]")

    def test_rare_reports_select_the_ultimate_model_and_its_colorway(self):
        old_name = "Ultimate 3-mode Controller — Rare 40th Anniversary Edition"
        for model in ("ultimate-3-mode-rare", old_name, "8BitDo " + old_name):
            with self.subTest(model=model):
                text = self.generate(issue(model))
                self.assertIn("select **8BitDo Ultimate 3-mode Controller for Xbox**", text)
                self.assertIn("choose **Rare 40th Anniversary Edition** under **Colorway**", text)
                self.assertIn("assets/controllers/ultimate-3-mode-rare.png", text)
                self.assertIn("https://www.8bitdo.com/ultimate-3-mode-controller-rare-40th/", text)
                self.assertIn("own receiver", text)
                self.assertNotIn("Home + B", text)
        standard = self.generate(issue("ultimate-3-mode"))
        self.assertIn("assets/controllers/ultimate-3-mode.png", standard)
        self.assertNotIn("ultimate-3-mode-rare", standard)
        for label in ("Rare", "Rare 40th Anniversary Edition", "Ultimate 3", "Other " + old_name):
            with self.subTest(label=label):
                self.assertIn("Model needs review", self.generate(issue(label)))

    def test_model_field_cannot_inject_markup_or_addresses(self):
        for label in ("![secret](https://example.org)", "AA:BB:CC:DD:EE:FF", "Pad 192.168.50.2"):
            with self.subTest(label=label):
                self.assertNotRegex(self.generate(issue(label)), r"secret|example\.org|AA:BB|192\.168")

    def test_unsupported_zero_2_cable_does_not_get_wired_setup_steps(self):
        text = self.generate(issue("8BitDo Zero 2", "USB cable"))
        self.assertRegex(text, r"(?i)bluetooth|unsupported|charging|not supported")
        self.assertNotRegex(text, r"(?i)\b(?:plug in|connect|attach|use) (?:the |a |your )?(?:USB|data) cable")

    def test_missing_or_unrelated_issue_is_silent(self):
        for body in (None, "", "How do I update?", "### Controller model for verification\n\n8BitDo Pro 3",
                     issue("_No response_")["issue"]["body"], issue()["issue"]["body"] * 2):
            with self.subTest(body=body):
                self.assertEqual(self.generate({"issue": {"number": 42, "body": body}}), "")

    def test_validated_report_selects_a_guide_without_publishing_other_fields(self):
        report = hardware.draft("0.32.0")
        report.update(controller="8BitDo Pro 3", distribution="PrivateDistro", desktop="PrivateDesktop",
                      mode="XInput", session="wayland", connection="receiver", usb_path="direct",
                      usb_id="2dc8:310b", steam="native", firmware="PrivateFirmware")
        report["trials"][0]["receiver_link"] = "pass"
        text = self.generate(hardware.validate(report), "--report")
        self.assert_pro3_guide(text)
        self.assertNotIn("Private", text)
        self.generate(dict(report, extra="secret"), "--report", invalid=True)

    def test_field_report_and_issue_form_select_the_same_guide(self):
        body = ("## Setup\r\n- Controller model for verification: Pro-3\r\n"
                "- Connection to test: receiver\r\n- Controller firmware: secret")
        self.assertEqual(self.generate({"issue": {"number": 42, "body": body}}), self.generate(issue()))

    def test_catalog_photo_and_steps_follow_the_selected_transport(self):
        for connection, step in (("Bluetooth", "bluetooth list"), ("USB cable", "data cable"),
                                 ("2.4 GHz receiver", "own receiver")):
            with self.subTest(connection=connection):
                text = self.generate(issue("Ultimate 2 Wireless Controller", connection))
                self.assertIn("ultimate-2-wireless.png", text)
                self.assertIn("https://www.8bitdo.com/ultimate-2-wireless-controller/", text)
                command = "bluetooth list" if connection == "Bluetooth" else "devices"
                self.assertIn(f"`pudgypad {command}`", text)
                self.assertIn(step, text)
                self.assertEqual("| Receiver connection |" in text, connection == "2.4 GHz receiver")
                self.assertNotIn("pro-3.png", text)
        for label in ("receiver", "Xbox", "8BitDo Pro 3 Receiver", "Other Pro 3"):
            with self.subTest(label=label):
                self.assertNotIn("![", self.generate(issue(label)))

    def test_nso_guide_includes_the_model_photo_and_keeps_wake_unverified(self):
        text = self.generate(issue("NSO SNES", "Bluetooth"))
        self.assertIn("NSO SNES Controller", text)
        self.assertIn("![NSO SNES Controller from the controller picker]", text)
        self.assertIn("https://raw.githubusercontent.com/SHRIVES93/pudgypad/main/assets/controllers/nso-snes.png", text)
        self.assertIn("pair directly with the adapter", text)
        self.assertIn("pudgypad bluetooth list", text)
        self.assertIn("Unverified", text)
        self.assertIn("Confirm the connection first", self.generate(issue("NSO GameCube", "Bluetooth")))

    def test_both_submission_templates_supply_the_expected_fields(self):
        templates = ROOT / ".github/ISSUE_TEMPLATE"
        form = (templates / "device-verification.yml").read_text(encoding="utf-8")
        report = (templates / "controller-report.md").read_text(encoding="utf-8")
        for label in ("Controller model for verification", "Connection to test"):
            self.assertIn(f"label: {label}\n", form)
            self.assertIn(f"- {label}:\n", report)
        for connection in ("2.4 GHz receiver", "USB cable", "Bluetooth"):
            self.assertIn(f"- {connection}\n", form)
        event = {"issue": {"number": 42, "body": report}}
        self.assertEqual(self.generate(event), "")
        event["issue"]["body"] = report.replace("verification:\n", "verification: 8BitDo Pro 3\n").replace(
            "Connection to test:\n", "Connection to test: 2.4 GHz receiver\n")
        self.assertEqual(self.generate(event), self.generate(issue()))
