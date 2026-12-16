"""Offline model identification, source records and shipped-photo integrity."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
from urllib.parse import urlsplit

from src.button_buddy import ROOT, controller_catalog as catalog


class ControllerCatalogTests(unittest.TestCase):
    def test_model_ids_are_unique_and_do_not_supply_hardware_identity(self):
        ids = [item["id"] for item in catalog.CONTROLLERS]
        self.assertEqual(len(ids), 30)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("unknown", ids)
        for item in catalog.CONTROLLERS:
            with self.subTest(model=item["id"]):
                self.assertRegex(item["id"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertTrue(item["name"].startswith("8BitDo "))
                self.assertTrue(item["connections"])
                self.assertTrue(item["connection_note"])
                self.assertNotIn("usb_id", item)
                self.assertNotIn("address", item)
                self.assertNotIn("wake", item)
                self.assertTrue((ROOT / item["evidence_path"]).is_file())

    def test_unknown_and_retired_ids_have_a_usable_independent_fallback(self):
        for identifier in ("unknown", "removed-model", "../../etc/passwd", None, [], 3):
            item = catalog.get(identifier)
            self.assertEqual(item["id"], "unknown")
            self.assertIsNone(item["image"])
            item["name"] = "Changed"
            self.assertNotEqual(catalog.UNKNOWN["name"], "Changed")

    def test_search_finds_names_aliases_and_partial_words_without_false_model_numbers(self):
        self.assertEqual([i["id"] for i in catalog.search("PRO3")], ["pro-3"])
        self.assertEqual([i["id"] for i in catalog.search("pro 3")], ["pro-3"])
        self.assertEqual([i["id"] for i in catalog.search("rare 40th")], ["ultimate-3-mode-rare"])
        self.assertIn("ultimate-2-4g", [i["id"] for i in catalog.search("ultimate 2.4G")])
        self.assertIn("micro", [i["id"] for i in catalog.search("small")])
        self.assertTrue(catalog.search("ulti"))
        self.assertEqual(catalog.search("a model that is not in the catalog"), [])
        self.assertEqual(len(catalog.search("  ")), len(catalog.CONTROLLERS))

    def test_callers_cannot_rename_shared_catalog_records(self):
        original = catalog.get("pro-3")
        item = catalog.get("pro-3")
        item["name"] = "My renamed controller"
        item["connections"] = ("Invented mode",)
        results = catalog.search("pro3")
        results[0]["image"] = "remote-url"
        self.assertEqual(catalog.get("pro-3"), original)

    def test_similar_models_stay_distinct_and_do_not_imply_tested_support(self):
        ids = ("ultimate-3-mode-rare", "ultimate-3-mode", "pro-3")
        items = [catalog.get(i) for i in ids]
        self.assertEqual(len({i["name"] for i in items}), 3)
        self.assertEqual(len({i["image"] for i in items}), 3)
        self.assertEqual(items[0]["evidence"], "Maintainer’s recorded controller")
        self.assertEqual(items[0]["evidence_path"], "docs/hardware-notes.md")
        self.assertIn("XInput and a direct 2.4 GHz receiver", items[2]["evidence"])
        self.assertEqual(items[2]["evidence_path"], "docs/hardware-notes.md")
        for item in catalog.CONTROLLERS[1:]:
            if item["id"] != "pro-3":
                self.assertEqual(item["evidence"], "Not personally tested")

    def test_connection_notes_distinguish_charging_and_console_receivers(self):
        zero = catalog.get("zero-2")
        self.assertEqual(zero["connections"], ("Bluetooth",))
        self.assertIn("not wired gameplay", zero["connection_note"])
        pad64 = catalog.get("64-2-4g")
        self.assertNotIn("2.4 GHz receiver", pad64["connections"])
        self.assertIn("Console receiver", pad64["connections"])
        self.assertIn("wired USB", pad64["connection_note"])
        self.assertIn("not that console receiver", pad64["connection_note"])

    def test_every_photo_has_official_provenance_and_matches_its_digest(self):
        directory = ROOT / "assets/controllers"
        manifest = json.loads((directory / "manifest.json").read_text())
        self.assertEqual(manifest["schema"], 1)
        records = {item["id"]: item for item in manifest["assets"]}
        self.assertEqual(set(records), {i["id"] for i in catalog.CONTROLLERS})
        self.assertEqual(len(records), len(manifest["assets"]))
        for item in catalog.CONTROLLERS:
            with self.subTest(model=item["id"]):
                record = records[item["id"]]
                path = ROOT / item["image"]
                self.assertEqual(path.parent, directory)
                self.assertEqual(path.name, record["file"])
                data = path.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", data[16:24]), (220, 165))
                self.assertEqual(record["dimensions"], [220, 165])
                self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
                self.assertRegex(record["source_sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(record["retrieved_on"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertGreaterEqual(record["source_frame"], 0)
                self.assertEqual(record["product_url"], item["product_url"])
                for field in ("source_page_url", "source_image_url", "product_url"):
                    url = urlsplit(record[field])
                    self.assertEqual(url.scheme, "https")
                    self.assertIn(url.hostname, ("support.8bitdo.com", "www.8bitdo.com"))

    def test_offline_bundle_is_bounded_and_retains_its_rights_notice(self):
        directory = ROOT / "assets/controllers"
        files = set(p.name for p in directory.iterdir() if p.is_file())
        expected = {Path(item["image"]).name for item in catalog.CONTROLLERS}
        self.assertEqual(files, expected | {"manifest.json", "README.md"})
        self.assertLess(sum(p.stat().st_size for p in directory.glob("*.png")), 2_000_000)
        notice = (directory / "README.md").read_text()
        self.assertIn("does not grant a license", notice)
        self.assertIn("not a complete sales inventory", notice)


if __name__ == "__main__":
    unittest.main()
