"""Offline model identification, source records and shipped-photo integrity."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
from urllib.parse import urlsplit

from src.button_buddy import ROOT, controller_catalog as catalog, hardware


NON_8BITDO_MODELS = {
    "nso-nes", "nso-famicom", "nso-snes", "nso-sfc", "nso-n64", "nso-genesis", "nso-gamecube",
    "xbox-one-bluetooth", "xbox-series", "dualshock-4", "dualsense", "switch-pro",
}


class ControllerCatalogTests(unittest.TestCase):
    def test_model_ids_are_unique_and_do_not_supply_hardware_identity(self):
        ids = [item["id"] for item in catalog.CONTROLLERS]
        self.assertEqual(len(ids), 29 + len(NON_8BITDO_MODELS))
        self.assertTrue(NON_8BITDO_MODELS.issubset(ids))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("unknown", ids)
        for item in catalog.CONTROLLERS:
            with self.subTest(model=item["id"]):
                self.assertRegex(item["id"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertEqual(item["name"].startswith("8BitDo "), item["id"] not in NON_8BITDO_MODELS)
                self.assertEqual(item["image"], f"assets/controllers/{item['id']}.png")
                self.assertTrue(item["connections"])
                self.assertTrue(item["connection_note"])
                self.assertNotIn("usb_id", item)
                self.assertNotIn("address", item)
                self.assertNotIn("wake", item)
                self.assertTrue((ROOT / item["evidence_path"]).is_file())

    def test_bluetooth_labels_are_searchable_without_implying_wake_or_using_another_models_photo(self):
        for query, identifier in (("NES", "nso-nes"), ("NSO FC", "nso-famicom"), ("SNES", "nso-snes"),
                                  ("NSO SFC", "nso-sfc"), ("NSO N64", "nso-n64"),
                                  ("Mega Drive", "nso-genesis"), ("GameCube", "nso-gamecube"),
                                  ("Xbox One", "xbox-one-bluetooth"), ("Series S", "xbox-series"),
                                  ("PS4", "dualshock-4"), ("PS5", "dualsense"), ("Switch Pro", "switch-pro")):
            with self.subTest(query=query):
                item = catalog.get(identifier)
                self.assertIn(item, catalog.search(query, verified=False))
                self.assertTrue(hardware.LABEL.fullmatch(item["name"]))
                self.assertTrue(item["product_url"].startswith("https://"))
                self.assertEqual(item["image"], f"assets/controllers/{identifier}.png")
                self.assertEqual(item["colorways"], ())
                self.assertFalse(item["verified"])
        self.assertEqual({item["id"] for item in catalog.search("Nintendo Switch Online")},
                         {key for key in NON_8BITDO_MODELS if key.startswith("nso-")})
        for model in ("nso-nes", "nso-famicom", "nso-snes", "nso-sfc"):
            self.assertIn("Start", catalog.get(model)["connection_note"])
        gamecube = catalog.get("nso-gamecube")
        self.assertNotIn("8BitDo USB Wireless Adapter", gamecube["connections"])
        self.assertIn("unconfirmed", gamecube["connection_note"])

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
        self.assertEqual([i["id"] for i in catalog.search("rare 40th")], ["ultimate-3-mode"])
        self.assertEqual([i["id"] for i in catalog.search("pro 3 orange")], ["pro-3"])
        self.assertEqual(catalog.search("pro 3 purple orange"), [])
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

    def test_colorways_stay_on_their_model_and_keep_their_own_images(self):
        self.assertEqual(set(catalog._FINISHES), {item["id"] for item in catalog.CONTROLLERS} - NON_8BITDO_MODELS)
        for item in catalog.CONTROLLERS:
            finishes = item["colorways"]
            self.assertEqual(bool(finishes), item["id"] not in NON_8BITDO_MODELS)
            self.assertEqual(len(finishes), len({choice["id"] for choice in finishes}))
            self.assertEqual(len(finishes), len({choice["name"] for choice in finishes}))
            for option in finishes:
                self.assertRegex(option["id"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertEqual(set(option), {"id", "name", "image"})
        rare = catalog.get("ultimate-3-mode-rare")
        self.assertEqual(rare, catalog.get("ultimate-3-mode"))
        self.assertNotIn("ultimate-3-mode-rare", [c["id"] for c in catalog.CONTROLLERS])
        photos = {c["id"]: c["image"] for c in rare["colorways"]}
        self.assertEqual(photos["rare-40th"], "assets/controllers/ultimate-3-mode-rare.png")
        self.assertIn("jade", photos)
        rare["colorways"][0]["name"] = "Changed"
        self.assertNotEqual(rare, catalog.get("ultimate-3-mode"))
        self.assertFalse(catalog.get("unknown")["colorways"])

    def test_verified_filter_composes_with_search_and_keeps_hardware_variants_distinct(self):
        approved = {i["id"] for i in catalog.search(verified=True)}
        self.assertEqual(approved, {"ultimate-3-mode", "pro-3"})
        remaining = {i["id"] for i in catalog.search(verified=False)}
        self.assertEqual(remaining, {i["id"] for i in catalog.CONTROLLERS} - approved)
        self.assertTrue({"pro-2", "pro-2-wired", "pro-2-wired-xbox"}.issubset(remaining))
        self.assertFalse(catalog.get("unknown")["verified"])
        self.assertEqual(catalog.search("rare", verified=False), [])
        self.assertEqual(catalog.search("rare", verified=True), [catalog.get("ultimate-3-mode")])
        self.assertIn("Rare 40th", catalog.get("ultimate-3-mode")["evidence"])
        for model in approved:
            self.assertIn("2.4 GHz", catalog.get(model)["evidence"])
            self.assertEqual(catalog.get(model)["evidence_path"], "docs/hardware-notes.md")
        for model in remaining:
            self.assertEqual(catalog.get(model)["evidence"], "Not personally tested")

    def photos(self):
        for model in catalog.CONTROLLERS:
            yield model
            for finish in model["colorways"]:
                if finish["image"]:
                    yield {"id": Path(finish["image"]).stem, "image": finish["image"],
                           "product_url": catalog.RARE_URL}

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
        self.assertEqual(set(records), {i["id"] for i in self.photos()})
        self.assertEqual(len(records), len(manifest["assets"]))
        self.assertEqual(len({r["sha256"] for r in records.values()}), len(records))
        for item in self.photos():
            with self.subTest(model=item["id"]):
                record = records[item["id"]]
                path = ROOT / item["image"]
                self.assertEqual(path.parent, directory)
                self.assertEqual(path.name, record["file"])
                data = path.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", data[16:24]), (220, 165))
                self.assertEqual(data[24:26], b"\x08\x02")  # 8-bit RGB
                self.assertEqual(record["dimensions"], [220, 165])
                self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
                self.assertRegex(record["source_sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(record["retrieved_on"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertGreaterEqual(record["source_frame"], 0)
                self.assertEqual(record["product_url"], item["product_url"])
                self.assertTrue(record["source_alt"].strip())
                if item["id"].startswith("nso-") or item["id"] == "switch-pro":
                    hosts = {"www.nintendo.com", "assets.nintendo.com", "support.nintendo.com",
                             "en-americas-support.nintendo.com"}
                elif item["id"].startswith("xbox-"):
                    hosts = {"news.xbox.com", "www.xbox.com", "xboxwire.thesourcemediaassets.com",
                             "www.microsoft.com", "cdn-dynmedia-1.microsoft.com"}
                elif item["id"] in {"dualshock-4", "dualsense"}:
                    hosts = {"www.playstation.com", "gmedia.playstation.com"}
                else:
                    hosts = {"support.8bitdo.com", "www.8bitdo.com"}
                for field in ("source_page_url", "source_image_url", "product_url"):
                    url = urlsplit(record[field])
                    self.assertEqual(url.scheme, "https")
                    self.assertIn(url.hostname, hosts)

    def test_offline_bundle_is_bounded_and_retains_its_rights_notice(self):
        directory = ROOT / "assets/controllers"
        files = set(p.name for p in directory.iterdir() if p.is_file())
        expected = {Path(item["image"]).name for item in self.photos()}
        self.assertEqual(files, expected | {"manifest.json", "README.md"})
        self.assertLess(sum(p.stat().st_size for p in directory.glob("*.png")), 2_000_000)
        notice = (directory / "README.md").read_text()
        self.assertIn("does not grant a license", notice)
        self.assertIn("not a complete sales inventory", notice)


if __name__ == "__main__":
    unittest.main()
