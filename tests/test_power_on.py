"""Model evidence must not become a claim about BIOS settings or receiver wake."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.button_buddy import power_on
from src.button_buddy.power_on_catalog import CATALOG


def msi(model="Z390-A PRO", **changes):
    return {"board_vendor": "Micro-Star International Co., Ltd.", "board_name": model,
            "bios_vendor": "American Megatrends Inc.", "bios_version": "1.20",
            "bios_date": "01/02/2023", **changes}


class IdentityTests(unittest.TestCase):
    def test_reads_only_public_identification_and_never_unique_identifiers(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            for field, value in msi().items():
                (root / field).write_text(value + "\n")
            for field in ("product_serial", "board_serial", "product_uuid", "chassis_serial", "modalias"):
                (root / field).write_text("private-unique-machine-identifier")
            opened = []
            original = Path.open

            def track(path, *args, **kwargs):
                opened.append(path.name)
                self.assertEqual(args, ("rb",))
                return original(path, *args, **kwargs)

            with patch.object(Path, "open", track), patch.object(power_on, "DMI_ROOT", root):
                data = power_on.report()
            self.assertEqual(set(opened), set(power_on.FIELDS))
            self.assertEqual(data["identity"]["board_name"], "Z390-A PRO")
            self.assertEqual(data["status"], "documented")
            self.assertNotIn("private-unique", repr(data))
            self.assertNotIn("private-unique", power_on.describe(data))

    def test_missing_or_unreadable_dmi_is_unknown_without_privileged_fallback(self):
        with TemporaryDirectory() as temporary:
            data = power_on.read_identity(Path(temporary) / "missing")
        self.assertTrue(all(value is None for value in data.values()))
        with patch.object(Path, "open", side_effect=PermissionError("private/path")):
            result = power_on.report()
        self.assertEqual(result["status"], "unknown")
        self.assertNotIn("private/path", repr(result))
        self.assertIn("did not provide", result["summary"])

    def test_invalid_long_or_placeholder_values_do_not_match_or_leak_control_text(self):
        invalid = (b"To Be Filled By O.E.M.\n", b"Default string\n", b"x" * 257,
                   b"Z390-A PRO\x1b[31m\n", b"Z390-A\nPRO\n", b"\xff\n",
                   "Z390-A PRO\u202e".encode(), b"\x00")
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "board_vendor").write_text("MSI\n")
            for value in invalid:
                with self.subTest(value=value):
                    (root / "board_name").write_bytes(value)
                    identity = power_on.read_identity(root)
                    self.assertIsNone(identity["board_name"])
                    self.assertEqual(power_on.report(identity)["status"], "unknown")

    def test_explicit_empty_identity_never_reads_the_host(self):
        with patch.object(power_on, "read_identity", side_effect=AssertionError("Host read")):
            data = power_on.report({})
        self.assertEqual(data["status"], "unknown")
        self.assertEqual(set(data["identity"]), set(power_on.FIELDS))

    def test_injected_private_fields_and_control_values_are_omitted(self):
        data = power_on.report(msi(product_serial="private-secret", board_name="\x1b[2J",
                                   bios_version="version\nforged report"))
        self.assertNotIn("private-secret", repr(data))
        self.assertNotIn("product_serial", data["identity"])
        self.assertIsNone(data["identity"]["bios_version"])
        self.assertEqual(data["status"], "unknown")


class EvidenceTests(unittest.TestCase):
    def test_documented_board_never_confirms_settings_or_receiver(self):
        data = power_on.report(msi())
        self.assertEqual(data["status"], "documented")
        self.assertEqual(data["title"], "Motherboard support documented")
        self.assertEqual(data["firmware_settings"], "not_checked")
        self.assertEqual(data["receiver"], "unverified")
        self.assertIn("does not specify a BIOS", data["bios_scope"])
        self.assertIn("Resume By USB Device", " ".join(data["settings"]))
        self.assertTrue(data["sources"])

    def test_negative_result_requires_a_listed_model_and_vendor(self):
        data = power_on.report(msi("MAG B550 TOMAHAWK"))
        self.assertEqual(data["status"], "unsupported")
        self.assertEqual(data["settings"], [])
        self.assertIn("Wake from sleep is a separate", data["summary"])
        for values in (msi("MAG B550 TOMAHAWK MAX WIFI"),
                       msi("MAG B550 TOMAHAWK", board_vendor="Other vendor"),
                       msi("B550"), msi("B550M PRO-VDH WIFI EXTRA")):
            with self.subTest(values=values):
                self.assertEqual(power_on.report(values)["status"], "unknown")

    def test_model_variants_and_board_revisions_are_preserved(self):
        for model, status in (("970 Pro3 R2.0", "documented"), ("970 Pro3", "unknown"),
                              ("970 Pro3 R1.0", "unknown"), ("970 Pro3 R2.0 OEM", "unknown")):
            with self.subTest(model=model):
                data = power_on.report({"board_vendor": "ASRock", "board_name": model})
                self.assertEqual(data["status"], status)
        known = power_on.report({"board_vendor": "ASRock", "board_name": "970 Pro3 R2.0"})
        self.assertIn("not game-controller", " ".join(known["limitations"]))

    def test_case_and_spacing_normalize_without_partial_model_matching(self):
        self.assertEqual(power_on.report(msi(" z390-a  pro ", board_vendor=" msI "))["status"], "documented")
        for model in ("Z390-A", "Z390-A PRO MAX", "New Z390-A PRO", "Z390APRO", "MS-7B98"):
            self.assertEqual(power_on.report(msi(model))["status"], "unknown", model)

    def test_msi_board_code_suffix_keeps_the_entire_model_and_original_identity(self):
        samples = (("MPG Z390 GAMING EDGE AC (MS-7B17)", "documented"),
                   ("B550-A PRO (MS-7C56)", "unsupported"),
                   ("MAG B550 TOMAHAWK MAX WIFI (MS-7C91)", "unknown"),
                   ("MS-7C56", "unknown"),
                   ("B550-A PRO (MS-7C56) extra", "unknown"),
                   ("B550-A PRO (MS-7C56) (MS-7C56)", "unknown"),
                   ("B550-A PRO (MS-7C56-REV2)", "unknown"))
        for model, status in samples:
            with self.subTest(model=model):
                data = power_on.report(msi(model))
                self.assertEqual(data["status"], status)
                self.assertEqual(data["identity"]["board_name"], model)
        self.assertEqual(power_on.report(msi("B550-A PRO (MS-7C56)", board_vendor="ASRock"))["status"], "unknown")

    def test_system_and_board_keys_can_resolve_one_nuc_record(self):
        data = power_on.report({"sys_vendor": "Intel(R) Client Systems", "product_name": "NUC12DCMi9",
                                "board_vendor": "Intel Corporation", "board_name": "NUC12EDBi9"})
        self.assertEqual(data["status"], "documented")
        self.assertEqual(data["profile"], "intel-nuc12-extreme-pro-x")
        self.assertIn("Deep S4/S5", " ".join(data["settings"]))
        self.assertEqual(power_on.report({"sys_vendor": "Intel Corporation", "product_name": "NUC12"})["status"], "unknown")

    def test_missing_bios_is_visible_not_a_guessed_version(self):
        data = power_on.report(msi(bios_version=None, bios_date=None))
        self.assertEqual(data["status"], "documented")
        self.assertIsNone(data["identity"]["bios_version"])
        self.assertIn("BIOS: Unavailable", power_on.describe(data))
        self.assertIn("not verification of every BIOS", data["bios_scope"])

    def test_dell_system_match_preserves_dedicated_port_and_peripheral_limits(self):
        data = power_on.report({"sys_vendor": "Dell Inc.", "product_name": "OptiPlex 5050"})
        self.assertEqual(data["status"], "documented")
        self.assertIn("does not apply to every rear USB port", " ".join(data["settings"]))
        self.assertIn("Game-controller receiver power-on remains unverified", " ".join(data["limitations"]))
        for model in ("OptiPlex 5040", "OptiPlex 5050 AIO", "OptiPlex 7050"):
            self.assertEqual(power_on.report({"sys_vendor": "Dell Inc.", "product_name": model})["status"], "unknown")

    def test_exact_firmware_scope_never_uses_generic_version_ordering(self):
        profile = replace(CATALOG[0], bios_versions=("1.9",), board_versions=("2.0",))
        with patch.object(power_on, "CATALOG", (profile,)):
            supported = power_on.report(msi(bios_version="1.9", board_version="2.0"))
            self.assertEqual(supported["status"], "documented")
            for bios, revision in (("1.10", "2.0"), ("1.9-beta", "2.0"), (None, "2.0"),
                                    ("1.9", "2.1"), ("1.9", None)):
                with self.subTest(bios=bios, revision=revision):
                    data = power_on.report(msi(bios_version=bios, board_version=revision))
                    self.assertEqual(data["status"], "unknown")
                    self.assertIn("outside its documented scope", data["summary"])
                    self.assertEqual(data["settings"], [])
                    self.assertTrue(data["sources"])

    def test_overlapping_records_fail_to_unknown_instead_of_first_match(self):
        contradictory = replace(CATALOG[0], key="synthetic-negative", status="unsupported")
        with patch.object(power_on, "CATALOG", (CATALOG[0], contradictory)):
            data = power_on.report(msi())
        self.assertEqual(data["status"], "unknown")
        self.assertIsNone(data["profile"])
        self.assertIn("overlap", data["summary"])

    def test_virtual_machine_identity_cannot_certify_a_host_board(self):
        for vendor, product in (("QEMU", "Standard PC"), ("VMware, Inc.", "VMware Virtual Platform"),
                                ("Microsoft Corporation", "Virtual Machine")):
            with self.subTest(vendor=vendor):
                data = power_on.report(msi(sys_vendor=vendor, product_name=product))
                self.assertEqual(data["status"], "unknown")
                self.assertIn("virtual machine", data["summary"])

    def test_linux_wake_status_and_controller_identity_are_not_capability_inputs(self):
        data = power_on.report({"wakeup": "enabled", "usb_id": "2dc8:2031", "controller_wake": True})
        self.assertEqual(data["status"], "unknown")
        self.assertEqual(data["receiver"], "unverified")

    def test_catalog_changes_require_explicit_evidence_and_unambiguous_model_scope(self):
        keys, models = set(), set()
        for profile in CATALOG:
            self.assertNotIn(profile.key, keys)
            keys.add(profile.key)
            self.assertIn(profile.status, ("documented", "unsupported"))
            self.assertTrue(profile.sources)
            for source in profile.sources:
                self.assertTrue(source.url.startswith("https://"))
                self.assertTrue(source.title and source.reviewed)
            for match in profile.matches:
                self.assertIn(match.field, ("board_name", "product_name"))
                self.assertTrue(match.vendors and match.models)
                for vendor in match.vendors:
                    for model in match.models:
                        key = (match.field, vendor.casefold(), model.casefold())
                        self.assertNotIn(key, models, key)
                        models.add(key)

    def test_shared_text_keeps_sources_optional_without_losing_uncertainty(self):
        data = power_on.report(msi())
        self.assertIn("https://us.msi.com/faq/mb-3483", power_on.describe(data))
        compact = power_on.describe(data, include_sources=False)
        self.assertNotIn("https://", compact)
        self.assertIn("Selected receiver: unverified", compact)


if __name__ == "__main__":
    unittest.main()
