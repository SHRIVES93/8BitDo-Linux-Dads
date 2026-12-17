"""Inspect local Steam Input templates without running Steam or opening account settings."""
from pathlib import Path
import shlex
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import plex_layout as layout


def _parse(text):
    # Read the KeyValues subset used by Steam Input, preserving repeated groups.
    tokens = iter(shlex.split(text))

    def block():
        data = {}
        while True:
            key = next(tokens)
            if key == "}":
                return data
            value = next(tokens)
            if value == "{":
                value = block()
            if key == "group":
                data.setdefault("groups", []).append(value)
            else:
                data[key] = value

    if (next(tokens), next(tokens)) != ("controller_mappings", "{"):
        raise ValueError("Missing Steam Input header")
    parsed = block()
    if list(tokens):
        raise ValueError("Trailing data")
    return parsed


class PlexLayoutTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name).resolve()
        self.folder = self.root / "controller_base/templates"
        self.folder.mkdir(parents=True)
        self.first = self.folder / "controller_xbox360_pudgypad_plex.vdf"
        self.second = self.folder / "controller_xboxone_pudgypad_plex.vdf"

    def test_templates_and_undo_leave_other_layouts_alone(self):
        other = self.folder / "my_layout.vdf"
        other.write_text("personal")
        plan = layout.inspect(self.root)
        self.assertEqual(plan["state"], "available")
        self.assertEqual(list(self.folder.iterdir()), [other])
        layout.apply(self.root, plan, False)
        for path, kind in ((self.first, "controller_xbox360"), (self.second, "controller_xboxone")):
            template = _parse(path.read_text())
            self.assertEqual(template["version"], "3")
            self.assertEqual(template["controller_type"], kind)
            self.assertIn("PudgyPad Plex HTPC", template["title"])
            sources = template["preset"]["group_source_bindings"]
            self.assertEqual({g["mode"]: sources[g["id"]] for g in template["groups"]},
                             {"four_buttons": "button_diamond active", "dpad": "dpad active",
                              "switches": "switch active"})
            buttons = {key: entry["activators"] for group in template["groups"]
                       for key, entry in group["inputs"].items()}
            self.assertEqual({key: a["Full_Press"]["bindings"]["binding"].split(",")[0]
                              for key, a in buttons.items()}, {
                "button_a": "key_press ENTER", "button_b": "key_press ESCAPE", "button_x": "key_press SPACE",
                "button_y": "key_press S", "button_escape": "key_press I", "button_menu": "key_press H",
                "left_bumper": "key_press R", "right_bumper": "key_press F",
                "dpad_north": "key_press UP_ARROW", "dpad_south": "key_press DOWN_ARROW",
                "dpad_west": "key_press LEFT_ARROW", "dpad_east": "key_press RIGHT_ARROW"})
            select = buttons["button_menu"]
            self.assertEqual(select["Full_Press"]["settings"]["interruptable"], "1")
            self.assertEqual(select["Long_Press"]["settings"]["long_press_time"], "1000")
            self.assertEqual(select["Long_Press"]["bindings"]["binding"], "key_press E, Exit Plex")
        installed = layout.inspect(self.root)
        self.assertEqual(installed["state"], "managed")
        layout.apply(self.root, installed, True)
        self.assertEqual(list(self.folder.iterdir()), [other])
        self.assertEqual(other.read_text(), "personal")

    def test_edit_blocks_stale_undo_and_survives_fresh_undo(self):
        layout.apply(self.root, layout.inspect(self.root), False)
        plan = layout.inspect(self.root)
        self.first.write_text("edited")
        with self.assertRaises(ValueError):
            layout.apply(self.root, plan, True)
        self.assertTrue(self.second.exists())
        layout.apply(self.root, layout.inspect(self.root), True)
        self.assertEqual(self.first.read_text(), "edited")
        self.assertFalse(self.second.exists())
        self.assertEqual(layout.inspect(self.root)["state"], "unavailable")

    def test_missing_folder_redirects_and_replacements_block_install(self):
        plan = layout.inspect(self.root)
        target = self.folder.rename(self.root / "original")
        self.assertEqual(layout.inspect(self.root)["state"], "unavailable")
        self.folder.symlink_to(target)
        self.assertEqual(layout.inspect(self.root)["state"], "unavailable")
        self.folder.unlink()
        self.folder.mkdir()
        with self.assertRaises(ValueError):
            layout.apply(self.root, plan, False)
        self.assertFalse(self.first.exists())
        self.first.symlink_to(target / "unrelated")
        self.assertEqual(layout.inspect(self.root)["state"], "unavailable")

    def test_conflict_during_install_rolls_back_only_new_files(self):
        write = layout.startup._write

        def competing_writer(path, template, *, create):
            if path == self.second:
                path.write_text("new layout")
            write(path, template, create=create)

        with patch.object(layout.startup, "_write", side_effect=competing_writer):
            with self.assertRaises(FileExistsError):
                layout.apply(self.root, layout.inspect(self.root), False)
        self.assertFalse(self.first.exists())
        self.assertEqual(self.second.read_text(), "new layout")
