"""Synthetic system reports; no physical wake, power or CEC tests run here."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.button_buddy import hardware, system_report


def observation(status="fails"):
    data = system_report.draft("0.32.0")
    data["test_date"] = "2026-12-14"
    data["hardware"]["motherboard"].update(vendor="Fixture Manufacturer", model="Fixture Board", revision="Rev 2")
    data["hardware"]["network"].update(model="Fixture NIC", connection="onboard", driver="fixture_driver")
    data["software"].update(distribution="Fixture Linux 1", kernel="6.18.67-1", session="wayland", sleep_mode="deep")
    data["results"]["wol_sleep"].update(status=status, basis="observation",
                                          evidence="One direct LAN attempt after sleep; PC stayed asleep until the case button was used.")
    return data


class SystemReportTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "system.json"

    def test_draft_is_pure_and_every_hardware_result_starts_unclaimed(self):
        with patch("builtins.open") as opened, patch("pathlib.Path.read_text") as read, \
                patch("subprocess.run") as command, patch("socket.socket") as network:
            report = system_report.draft("0.32.0")
            self.assertIs(system_report.validate(report), report)
        for operation in (opened, read, command, network):
            operation.assert_not_called()
        self.assertEqual(report["kind"], "system")
        self.assertEqual(report["schema"], 1)
        self.assertEqual(report["source_commit"], "unknown")
        self.assertEqual(report["test_date"], "unknown")
        self.assertTrue(all(value == "unknown" for group in report["hardware"].values() for value in group.values()))
        self.assertTrue(all(value == "unknown" for value in report["software"].values()))
        self.assertTrue(all(value == "unknown" for value in report["changes"].values()))
        self.assertEqual(set(report["results"]), set(system_report.CAPABILITIES))
        for result in report["results"].values():
            self.assertEqual(result, {"status": "not_tested", "basis": "unknown", "evidence": "unknown"})

    def test_results_and_drafts_are_independent_and_validation_does_not_certify(self):
        report = observation("works")
        report["results"]["wol_sleep"]["evidence"] = "Two direct LAN attempts resumed this same setup from sleep."
        before = deepcopy(report)
        self.assertIs(system_report.validate(report, require_result=True), report)
        self.assertEqual(report, before)
        self.assertEqual(report["results"]["wol_shutdown"]["status"], "not_tested")
        self.assertEqual(report["results"]["usb_wake_sleep"]["status"], "not_tested")
        self.assertNotIn("overall", report)
        self.assertNotIn("out_of_box", report)
        self.assertEqual(system_report.draft("0.32.0")["results"]["wol_sleep"]["status"], "not_tested")

    def test_draft_check_and_contribution_check_are_explicitly_different(self):
        data = system_report.draft("0.32.0")
        self.assertIs(system_report.validate(data), data)
        with self.assertRaisesRegex(ValueError, "at least one result"):
            system_report.validate(data, require_result=True)
        self.assertIsNotNone(system_report.validate(observation(), require_result=True))

    def test_prechecks_do_not_establish_wake_or_count_as_a_contribution_result(self):
        report = system_report.draft("0.32.0")
        report["results"]["wol_shutdown"].update(basis="precheck", evidence="Magic packet was captured while the PC was awake; shutdown was not tried.")
        before = deepcopy(report)
        system_report.validate(report)
        self.assertEqual(report, before)
        with self.assertRaisesRegex(ValueError, "at least one result"):
            system_report.validate(report, require_result=True)
        for status in ("works", "intermittent", "fails"):
            report["results"]["wol_shutdown"]["status"] = status
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "actual observation"):
                system_report.validate(report)

    def test_claimed_results_require_evidence_and_the_appropriate_basis(self):
        for status in ("works", "intermittent", "fails", "unsupported"):
            for evidence in ("unknown", "works", "not_tested"):
                data = observation(status)
                data["results"]["wol_sleep"]["evidence"] = evidence
                with self.subTest(status=status, evidence=evidence), self.assertRaisesRegex(ValueError, "concrete reviewed evidence"):
                    system_report.validate(data)
        report = observation("unsupported")
        with self.assertRaisesRegex(ValueError, "affirmative documentation"):
            system_report.validate(report)
        report["results"]["wol_sleep"].update(basis="documentation", evidence="Fixture Board manual revision 2 page 7 explicitly excludes wake in this state.")
        self.assertIs(system_report.validate(report, require_result=True), report)
        report["results"]["wol_sleep"]["status"] = "works"
        with self.assertRaisesRegex(ValueError, "actual observation"):
            system_report.validate(report)

    def test_intermittent_is_kept_distinct_from_success_and_failure(self):
        report = observation("intermittent")
        report["results"]["wol_sleep"]["evidence"] = "Three attempts on this unchanged build; two resumed and one needed the case button."
        self.assertEqual(system_report.validate(report)["results"]["wol_sleep"]["status"], "intermittent")

    def test_configuration_changes_are_independent_and_require_details(self):
        report = observation()
        report["changes"].update(bios="yes", os="yes", add_on_hardware="yes")
        with self.assertRaisesRegex(ValueError, "describe the BIOS"):
            system_report.validate(report)
        report["changes"]["details"] = "Enabled firmware wake, set an OS wake rule and connected an external adapter."
        system_report.validate(report)
        self.assertEqual(report["changes"]["bios"], "yes")
        self.assertEqual(report["changes"]["os"], "yes")
        self.assertEqual(report["changes"]["add_on_hardware"], "yes")

    def test_dates_build_identity_and_public_product_identifiers(self):
        report = observation()
        report["version"] = "0.32.0-rc.1"
        report["source_commit"] = "a" * 40
        report["hardware"]["motherboard"]["bios_date"] = "2020-09-16"
        report["hardware"]["system"].update(cpu_model="Fixture CPU", power_supply_model="Fixture PSU")
        report["hardware"]["network"].update(pci_or_usb_id="1234:abcd", driver_version="6.18.67-1")
        report["hardware"]["usb"].update(usb_id="1234:ABCD", port="rear USB 3 via Fixture Hub")
        report["hardware"]["display"].update(av_receiver_or_soundbar_model="Fixture Soundbar",
                                               av_receiver_or_soundbar_firmware="1.2.3")
        self.assertIs(system_report.validate(report), report)
        for field, value in (("test_date", "2026-02-30"), ("test_date", "12/14/2026"),
                             ("source_commit", "short-sha"), ("version", "not a version"), ("schema", True)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                system_report.validate({**report, field: value})

    def test_unexpected_fields_and_invalid_choices_fail_closed(self):
        for group in (None, "hardware", "software", "changes", "results"):
            data = system_report.draft("0.32.0")
            target = data if group is None else data[group]
            target["unreviewed"] = "private content"
            with self.subTest(group=group), self.assertRaisesRegex(ValueError, "original"):
                system_report.validate(data)
        for field, value in (("status", "enabled"), ("basis", "automatically_verified"), ("evidence", None)):
            data = observation()
            data["results"]["wol_sleep"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                system_report.validate(data)
        with self.assertRaises(ValueError):
            system_report.validate(hardware.draft("0.32.0"))

    def test_common_network_identifiers_and_markup_are_rejected_in_labels_and_evidence(self):
        private = ("192.0.2.123", "02:11:22:33:44:55", "02-11-22-33-44-55", "fe80::1234%eth0",
                   "::1", "2001:db8::1", "fixture.local", "name@example.invalid",
                   "https://example.invalid/private", "<script>bad</script>", "model | forged row", "model\nprivate log")
        for value in private:
            for place in ("label", "evidence"):
                data = observation()
                if place == "label":
                    data["hardware"]["network"]["model"] = value
                else:
                    data["results"]["wol_sleep"]["evidence"] = "Test included " + value
                with self.subTest(value=value, place=place), self.assertRaises(ValueError) as caught:
                    system_report.validate(data)
                self.assertNotIn(value, str(caught.exception))

    def test_text_and_file_sizes_are_bounded(self):
        report = observation()
        report["results"]["wol_sleep"]["evidence"] = "a" * 501
        with self.assertRaises(ValueError):
            system_report.validate(report)
        self.path.write_bytes(b" " * (system_report.MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "32 KiB"):
            system_report.load(self.path)

    def test_duplicate_nested_json_fields_are_rejected_without_echoing_content(self):
        raw = json.dumps(observation()).replace('"model": "Fixture NIC"', '"model": "private label", "model": "Fixture NIC"')
        self.path.write_text(raw)
        with self.assertRaisesRegex(ValueError, "duplicate JSON field") as caught:
            system_report.load(self.path)
        self.assertNotIn("private label", str(caught.exception))

    def test_draft_write_is_private_exclusive_and_round_trips(self):
        report = system_report.write_draft(str(self.path), "0.32.0")
        original = self.path.read_bytes()
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(system_report.load(self.path), report)
        with self.assertRaises(FileExistsError):
            system_report.write_draft(self.path, "0.32.0")
        self.assertEqual(self.path.read_bytes(), original)
        link = self.path.with_name("link.json")
        link.symlink_to(self.path)
        with self.assertRaises(FileExistsError):
            system_report.write_draft(link, "0.32.0")
        self.assertEqual(self.path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
