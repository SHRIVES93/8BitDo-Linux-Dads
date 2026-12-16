"""Controller labels remain private, distinct and honest about manual checks."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from src.button_buddy import config, controller_profiles as profiles


USB = {"kind": "usb", "port": "1-9.2", "id": "2dc8:3106"}
BT = {"kind": "bluetooth", "adapter": "hci1", "address": "AA:BB:CC:DD:EE:FF"}


class ControllerProfileTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.directory = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(config, "CONFIG", self.directory / "preferences" / "config"))

    def save(self, changes=None, profile_id=None):
        return profiles.save(changes or {}, profile_id=profile_id, expected_revision=profiles.snapshot()[1])

    def raw(self, data):
        profiles.path().parent.mkdir(parents=True, exist_ok=True)
        profiles.path().write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def assert_rejected_unchanged(self, callback, error=ValueError):
        before = profiles.path().read_bytes()
        with self.assertRaises(error):
            callback()
        self.assertEqual(profiles.path().read_bytes(), before)

    def test_read_only_snapshot_creates_no_preferences_or_lock(self):
        self.assertEqual(profiles.load(), [])
        values, revision = profiles.snapshot()
        self.assertEqual(values, [])
        self.assertEqual(revision, config.revision([]))
        self.assertFalse(config.CONFIG.parent.exists())

    def test_same_model_gets_distinct_stable_ids(self):
        first, _ = self.save({"model_id": "ultimate-3-mode-rare", "nickname": "Family room", "color": "mint"})
        second, _ = self.save({"model_id": "ultimate-3-mode-rare", "nickname": "Spare", "color": "blue"})
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(UUID(first["id"]).version, 4)
        changed, _ = self.save({"nickname": "Chris's controller"}, first["id"])
        self.assertEqual(changed["id"], first["id"])
        self.assertEqual(profiles.load()[1], second)

    def test_legacy_labels_are_normalized_in_memory_until_an_explicit_save(self):
        rare = {"id": str(uuid4()), "model_id": "ultimate-3-mode-rare", "nickname": "Family room",
                "color": "blue", "binding": USB, "preferred_player": 1, "steam_player": 3,
                "steam_confirmed_at": "2026-12-14T10:00:00Z"}
        ordinary = {**rare, "id": str(uuid4()), "model_id": "pro-3", "binding": BT,
                    "nickname": "Purple", "color": "violet"}
        self.raw({"version": 1, "profiles": [rare, ordinary]})
        before = profiles.path().read_bytes()
        records, revision = profiles.snapshot()
        expected = [{**rare, "model_id": "ultimate-3-mode", "colorway": "rare-40th"},
                    {**ordinary, "colorway": None}]
        self.assertEqual(records, expected)
        self.assertEqual(profiles.path().read_bytes(), before)
        self.assertEqual(list(profiles.path().parent.iterdir()), [profiles.path()])
        saved, after = profiles.save({"model_id": rare["model_id"]}, profile_id=rare["id"],
                                     expected_revision=revision)
        self.assertEqual(saved, expected[0])
        self.assertEqual(after, revision)
        self.assertEqual(json.loads(profiles.path().read_text()), {"version": 1, "profiles": expected})

    def test_catalog_finishes_are_independent_from_label_color_and_steam(self):
        for model, finishes in (("pro-3", ("orange", "purple", "gray", "g-classic")),
                                ("ultimate-3-mode", ("black", "white", "jade", "rare-40th"))):
            saved, revision = self.save({"model_id": model, "color": "pink"})
            self.assertIsNone(saved["colorway"])
            checked, _ = profiles.confirm_steam_player(saved["id"], 2, expected_revision=revision)
            for finish in (*finishes, None):
                with self.subTest(model=model, finish=finish):
                    changed, _ = self.save({"colorway": finish}, saved["id"])
                    self.assertEqual(changed, {**checked, "colorway": finish})
                    self.assertEqual(profiles.load()[-1], changed)

    def test_partial_edits_preserve_the_finish_but_a_model_change_resets_it(self):
        saved, revision = self.save({"model_id": "pro-3", "colorway": "orange"})
        checked, _ = profiles.confirm_steam_player(saved["id"], 2, expected_revision=revision)
        renamed, _ = self.save({"nickname": "Spare", "model_id": "pro-3", "color": "amber"}, saved["id"])
        self.assertEqual(renamed, {**checked, "nickname": "Spare", "color": "amber"})
        changed, _ = self.save({"model_id": "ultimate-3-mode"}, saved["id"])
        self.assertEqual(changed, {**renamed, "model_id": "ultimate-3-mode", "colorway": None,
                                   "steam_player": None, "steam_confirmed_at": None})
        explicit, _ = self.save({"model_id": "pro-3", "colorway": "gray"}, saved["id"])
        linked, _ = self.save({"binding": USB}, saved["id"])
        self.assertEqual(linked, {**explicit, "binding": USB, "colorway": "gray"})

    def test_invalid_or_conflicting_finishes_never_replace_saved_profiles(self):
        saved, _ = self.save({"model_id": "pro-3", "colorway": "orange"})
        invalid = [{"colorway": value} for value in ("", "../gray", "rare-40th", "GRAY", False, 3, [], {})]
        invalid.extend([{"model_id": "unknown", "colorway": "orange"},
                        {"model_id": "ultimate-3-mode-rare", "colorway": "white"}])
        for change in invalid:
            with self.subTest(change=change):
                self.assert_rejected_unchanged(lambda: self.save(change, saved["id"]), profiles.ProfileError)
        for change in invalid:
            with self.subTest(on_disk=change):
                self.raw({"version": 1, "profiles": [{**saved, **change}]})
                self.assert_rejected_unchanged(profiles.load, profiles.ProfileError)

    def test_only_the_finish_can_be_missing_from_an_old_label(self):
        saved, _ = self.save({"model_id": "pro-3"})
        del saved["colorway"]
        for invalid in ({**saved, "extra": None}, {k: v for k, v in saved.items() if k != "color"}):
            self.raw({"version": 1, "profiles": [invalid]})
            self.assert_rejected_unchanged(profiles.load, profiles.ProfileError)

    def test_labels_are_private_and_do_not_rewrite_device_settings(self):
        config.CONFIG.parent.mkdir(parents=True)
        config.CONFIG.write_text("RESUME_DELAY=17\n", encoding="utf-8")
        saved, revision = self.save({"binding": USB, "preferred_player": 2})
        self.assertEqual(stat.S_IMODE(profiles.path().stat().st_mode), 0o600)
        self.assertEqual(config.CONFIG.read_text(), "RESUME_DELAY=17\n")
        self.assertFalse(config.CONFIG.with_name("startup.json").exists())
        profiles.delete(saved["id"], expected_revision=revision)
        self.assertEqual(config.CONFIG.read_text(), "RESUME_DELAY=17\n")
        self.assertEqual(profiles.load(), [])

    def test_returned_profiles_cannot_mutate_saved_state(self):
        binding = dict(USB)
        saved, _ = self.save({"binding": binding})
        binding["port"] = "2-7"
        saved["binding"]["port"] = "3-8"
        records, _ = profiles.snapshot()
        found = profiles.find_by_binding(records, USB)
        found["nickname"] = "Changed by a caller"
        self.assertEqual(records[0]["binding"], USB)
        self.assertEqual(profiles.load()[0]["binding"], USB)
        self.assertNotEqual(profiles.load()[0]["nickname"], found["nickname"])

    def test_bindings_use_discovered_usb_port_and_identity(self):
        self.assertEqual(profiles.binding_for({"port": "1-9.2", "id": "2DC8:3106", "name": "A receiver"}), USB)
        self.assertEqual(profiles.binding_for({"device": dict(USB)}), USB)
        self.assertEqual(profiles.binding_for({"kind": "bluetooth", "port": "1-9.2", "id": "2dc8:3106"}), USB)
        self.assertIsNone(profiles.find_by_binding([], None))

    def test_bluetooth_bindings_keep_adapter_and_controller_address(self):
        self.assertEqual(profiles.binding_for({**BT, "address": "aa:bb:cc:dd:ee:ff"}), BT)
        target = {"kind": "bluetooth-controller", "key": "bluetooth:hci1:AA:BB:CC:DD:EE:FF",
                  "adapter": "hci1", "port": "1-9.2", "id": "2dc8:3106"}
        self.assertEqual(profiles.binding_for(target), BT)
        target["adapter"] = "hci2"
        self.assertIsNone(profiles.binding_for(target))

    def test_missing_identity_never_guesses_from_name_or_shared_adapter(self):
        candidates = [None, "2dc8:3106", {"name": "8BitDo", "id": "2dc8:3106"},
                      {"port": "1-9.2", "name": "8BitDo"},
                      {"port": "../usb", "id": "2dc8:3106"},
                      {"address": "AA:BB:CC:DD:EE:FF"},
                      {"kind": "bluetooth-controller", "port": "1-9.2", "id": "2dc8:3106", "adapter": "hci1"},
                      {**BT, "address": "invalid", "port": "1-9.2", "id": "2dc8:3106"}]
        for candidate in candidates:
            with self.subTest(candidate=candidate):
                self.assertIsNone(profiles.binding_for(candidate))

    def test_same_usb_id_on_different_ports_remains_distinct(self):
        first, _ = self.save({"binding": USB})
        other = {**USB, "port": "1-9.3"}
        second, _ = self.save({"binding": other})
        self.assertEqual(profiles.find_by_binding(profiles.load(), USB), first)
        self.assertEqual(profiles.find_by_binding(profiles.load(), other), second)
        self.assertIsNone(profiles.find_by_binding(profiles.load(), {**USB, "id": "2dc8:0000"}))

    def test_duplicate_connection_is_rejected_without_losing_other_labels(self):
        first, _ = self.save({"binding": USB})
        second, _ = self.save({"nickname": "Spare"})
        self.assert_rejected_unchanged(lambda: self.save({"binding": USB}))
        self.assert_rejected_unchanged(lambda: self.save({"binding": USB}, second["id"]))
        self.save({"binding": None}, first["id"])
        updated, _ = self.save({"binding": USB}, second["id"])
        self.assertEqual(updated["binding"], USB)

    def test_bluetooth_controllers_and_adapters_are_not_collapsed(self):
        first, _ = self.save({"binding": BT})
        self.save({"binding": {**BT, "address": "AA:BB:CC:DD:EE:01"}})
        self.save({"binding": {**BT, "adapter": "hci2"}})
        self.assertEqual(len(profiles.load()), 3)
        self.assertEqual(profiles.find_by_binding(profiles.load(), BT)["id"], first["id"])
        self.assert_rejected_unchanged(lambda: self.save({"binding": BT}))

    def test_preference_is_not_presented_as_a_steam_observation(self):
        saved, _ = self.save({"preferred_player": 4})
        self.assertEqual(saved["preferred_player"], 4)
        self.assertIsNone(saved["steam_player"])
        self.assertIsNone(saved["steam_confirmed_at"])

    def test_manual_steam_check_records_date_and_can_be_cleared(self):
        saved, revision = self.save()
        before = datetime.now(timezone.utc).replace(microsecond=0)
        checked, revision = profiles.confirm_steam_player(saved["id"], 2, expected_revision=revision)
        stamp = datetime.strptime(checked["steam_confirmed_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        self.assertGreaterEqual(stamp, before)
        self.assertLessEqual(stamp, datetime.now(timezone.utc))
        self.assertEqual(checked["steam_player"], 2)
        cleared, _ = profiles.confirm_steam_player(saved["id"], None, expected_revision=revision)
        self.assertIsNone(cleared["steam_player"])
        self.assertIsNone(cleared["steam_confirmed_at"])

    def test_identity_or_player_changes_invalidate_old_steam_confirmation(self):
        for changes in ({"model_id": "pro-3"}, {"binding": USB}, {"preferred_player": 2}):
            with self.subTest(changes=changes):
                saved, revision = self.save()
                checked, revision = profiles.confirm_steam_player(saved["id"], 1, expected_revision=revision)
                updated, _ = profiles.save(changes, profile_id=saved["id"], expected_revision=revision)
                self.assertIsNotNone(checked["steam_confirmed_at"])
                self.assertIsNone(updated["steam_confirmed_at"])
                self.assertIsNone(updated["steam_player"])

    def test_cosmetic_and_unchanged_identity_edits_preserve_confirmation(self):
        saved, revision = self.save({"model_id": "ultimate-3-mode-rare", "binding": USB, "preferred_player": 1})
        checked, revision = profiles.confirm_steam_player(saved["id"], 1, expected_revision=revision)
        updated, _ = profiles.save({"nickname": "  Family room  ", "color": "mint", "binding": USB,
                                    "model_id": "ultimate-3-mode-rare", "preferred_player": 1},
                                   profile_id=saved["id"], expected_revision=revision)
        self.assertEqual(updated["nickname"], "Family room")
        self.assertEqual(updated["steam_player"], checked["steam_player"])
        self.assertEqual(updated["steam_confirmed_at"], checked["steam_confirmed_at"])

    def test_all_mutations_require_a_current_revision(self):
        saved, old_revision = self.save()
        self.save({"nickname": "A newer label"}, saved["id"])
        actions = [lambda: profiles.save({"color": "pink"}, profile_id=saved["id"], expected_revision=old_revision),
                   lambda: profiles.save({}, expected_revision=old_revision),
                   lambda: profiles.delete(saved["id"], expected_revision=old_revision),
                   lambda: profiles.confirm_steam_player(saved["id"], 3, expected_revision=old_revision)]
        for action in actions:
            with self.subTest(action=action):
                self.assert_rejected_unchanged(action, config.SettingsConflict)
        updated, _ = self.save({"color": "pink"}, saved["id"])
        self.assertEqual(updated["nickname"], "A newer label")

    def test_missing_profile_cannot_be_recreated_by_a_stale_edit(self):
        saved, revision = self.save()
        revision = profiles.delete(saved["id"], expected_revision=revision)
        for action in (lambda: profiles.save({}, profile_id=saved["id"], expected_revision=revision),
                       lambda: profiles.delete(saved["id"], expected_revision=revision),
                       lambda: profiles.confirm_steam_player(saved["id"], 1, expected_revision=revision)):
            self.assert_rejected_unchanged(action, config.SettingsConflict)

    def test_revision_is_required_and_observation_fields_are_not_editable(self):
        saved, _ = self.save()
        for action in (lambda: profiles.save({}), lambda: profiles.delete(saved["id"]),
                       lambda: profiles.confirm_steam_player(saved["id"], 1)):
            with self.assertRaises(TypeError):
                action()
        for key, value in (("id", str(uuid4())), ("steam_player", 2), ("steam_confirmed_at", "2026-12-14T10:00:00Z")):
            self.assert_rejected_unchanged(lambda: self.save({key: value}, saved["id"]))

    def test_bad_fields_do_not_replace_working_labels(self):
        saved, revision = self.save()
        changes = [{"nickname": ""}, {"nickname": "   "}, {"nickname": "bad\nname"}, {"nickname": "x" * 81},
                   {"nickname": 1}, {"color": "#123456"}, {"color": []}, {"model_id": "../model"},
                   {"model_id": 4}, {"preferred_player": True}, {"preferred_player": 0},
                   {"preferred_player": 5}, {"preferred_player": "1"}, {"binding": {"id": "2dc8:3106"}},
                   {"binding": {**USB, "extra": "unexpected"}}, {"binding": {**BT, "adapter": "../hci1"}}]
        for change in changes:
            with self.subTest(change=change):
                self.assert_rejected_unchanged(lambda: self.save(change, saved["id"]))
        for player in (True, 0, 5, "2", []):
            self.assert_rejected_unchanged(lambda: profiles.confirm_steam_player(saved["id"], player, expected_revision=revision))

    def test_malformed_future_and_duplicate_json_preserve_the_file(self):
        invalid = ["{broken", '{"version":1,"version":1,"profiles":[]}',
                   '{"version":2,"profiles":[]}', '{"version":true,"profiles":[]}',
                   '{"version":1,"profiles":[],"future":true}', '{"version":1,"profiles":{}}']
        for raw in invalid:
            with self.subTest(raw=raw):
                self.raw(raw)
                self.assert_rejected_unchanged(profiles.load)
                self.assert_rejected_unchanged(lambda: profiles.save({}, expected_revision=config.revision([])))

    def test_corrupt_records_and_duplicate_ids_or_bindings_are_not_discarded(self):
        saved, revision = self.save({"binding": USB})
        different = {**deepcopy(saved), "id": str(uuid4())}
        invalid_profiles = [[saved, saved], [saved, different], [{**saved, "id": "not-a-uuid"}],
                            [{**saved, "steam_player": 1}], [{**saved, "steam_confirmed_at": "2026-12-14T10:00:00Z"}],
                            [{**saved, "steam_player": 1, "steam_confirmed_at": "2026-02-31T10:00:00Z"}]]
        for records in invalid_profiles:
            with self.subTest(records=records):
                self.raw({"version": 1, "profiles": records})
                self.assert_rejected_unchanged(profiles.load)
                self.assert_rejected_unchanged(lambda: profiles.save({}, expected_revision=revision))

    def test_oversized_files_and_label_lists_are_left_unchanged(self):
        self.raw(" " * (profiles.MAX_BYTES + 1))
        self.assert_rejected_unchanged(profiles.load)
        self.assert_rejected_unchanged(lambda: profiles.save({}, expected_revision=config.revision([])))
        profiles.path().unlink()
        saved, revision = self.save()
        many = [{**saved, "id": str(uuid4())} for _ in range(profiles.MAX_PROFILES)]
        self.raw({"version": 1, "profiles": many})
        self.assertEqual(len(profiles.load()), profiles.MAX_PROFILES)
        self.assert_rejected_unchanged(lambda: self.save())
        self.raw({"version": 1, "profiles": many + [saved]})
        self.assert_rejected_unchanged(profiles.load)

    def test_symlinks_and_non_regular_files_are_never_followed_or_overwritten(self):
        profiles.path().parent.mkdir(parents=True)
        other = self.directory / "unrelated.json"
        other.write_text('{"version":1,"profiles":[]}', encoding="utf-8")
        profiles.path().symlink_to(other)
        with self.assertRaises(ValueError):
            profiles.load()
        with self.assertRaises(ValueError):
            profiles.save({}, expected_revision=config.revision([]))
        self.assertTrue(profiles.path().is_symlink())
        self.assertEqual(other.read_text(), '{"version":1,"profiles":[]}')
        other.unlink()
        with self.assertRaises(ValueError):
            profiles.load()
        profiles.path().unlink()
        profiles.path().mkdir()
        with self.assertRaises(ValueError):
            profiles.load()
        profiles.path().rmdir()
        os.mkfifo(profiles.path())
        with self.assertRaises(ValueError):
            profiles.load()

    def test_failed_atomic_replace_preserves_previous_labels_and_cleans_temp(self):
        saved, _ = self.save()
        with patch.object(profiles.os, "replace", side_effect=OSError("Simulated disk error")):
            self.assert_rejected_unchanged(lambda: self.save({"nickname": "New name"}, saved["id"]), OSError)
        self.assertEqual(list(config.CONFIG.parent.glob(".controller-labels-*")), [])

    def test_replacement_restores_private_mode(self):
        saved, _ = self.save()
        profiles.path().chmod(0o644)
        self.save({"color": "violet"}, saved["id"])
        self.assertEqual(stat.S_IMODE(profiles.path().stat().st_mode), 0o600)

    def test_real_process_with_old_snapshot_cannot_drop_another_controllers_label(self):
        script = """
import sys
from pathlib import Path
from src.button_buddy import config, controller_profiles as profiles
config.CONFIG = Path(sys.argv[1])
_, revision = profiles.snapshot()
print('ready', flush=True)
sys.stdin.readline()
try:
    profiles.save({'nickname': 'Stale writer'}, expected_revision=revision)
except config.SettingsConflict:
    print('conflict', flush=True)
else:
    raise AssertionError('Stale writer overwrote newer labels')
"""
        child = subprocess.Popen([sys.executable, "-c", script, str(config.CONFIG)], cwd=config.ROOT,
                                 text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(lambda: child.kill() if child.poll() is None else None)
        self.assertEqual(child.stdout.readline().strip(), "ready")
        saved, _ = self.save({"nickname": "New controller"})
        output, error = child.communicate("continue\n", timeout=5)
        self.assertEqual(child.returncode, 0, error)
        self.assertEqual(output.strip(), "conflict")
        self.assertEqual(profiles.load(), [saved])

    def test_ui_label_mutations_decline_a_busy_setup_thread_and_retry(self):
        saved, revision = self.save({"nickname": "Original"})
        entered = threading.Event()
        release = threading.Event()

        def hold():
            with config.transaction():
                entered.set()
                release.wait(5)

        worker = threading.Thread(target=hold)
        worker.start()
        try:
            self.assertTrue(entered.wait(2))
            actions = [lambda: profiles.save({"nickname": "Updated"}, profile_id=saved["id"], expected_revision=revision, blocking=False),
                       lambda: profiles.delete(saved["id"], expected_revision=revision, blocking=False),
                       lambda: profiles.confirm_steam_player(saved["id"], 1, expected_revision=revision, blocking=False)]
            for action in actions:
                self.assert_rejected_unchanged(action, config.SettingsConflict)
            self.assertEqual(profiles.load(), [saved])
        finally:
            release.set()
            worker.join(2)
        updated, revision = profiles.save({"nickname": "Updated"}, profile_id=saved["id"], expected_revision=revision, blocking=False)
        self.assertEqual(updated["nickname"], "Updated")
        checked, revision = profiles.confirm_steam_player(saved["id"], 1, expected_revision=revision, blocking=False)
        self.assertEqual(checked["steam_player"], 1)
        profiles.delete(saved["id"], expected_revision=revision, blocking=False)
        self.assertEqual(profiles.load(), [])

    def test_ui_label_mutations_decline_login_repair_in_another_process(self):
        saved, revision = self.save()
        script = """
import sys
from pathlib import Path
from src.button_buddy import config
config.CONFIG = Path(sys.argv[1])
with config.transaction():
    print('locked', flush=True)
    sys.stdin.readline()
"""
        process = subprocess.Popen([sys.executable, "-c", script, str(config.CONFIG)], cwd=config.ROOT,
                                   text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        self.assertEqual(process.stdout.readline().strip(), "locked")
        actions = [lambda: profiles.save({"color": "coral"}, profile_id=saved["id"], expected_revision=revision, blocking=False),
                   lambda: profiles.delete(saved["id"], expected_revision=revision, blocking=False),
                   lambda: profiles.confirm_steam_player(saved["id"], 3, expected_revision=revision, blocking=False)]
        for action in actions:
            self.assert_rejected_unchanged(action, config.SettingsConflict)
        output, error = process.communicate("release\n", timeout=5)
        self.assertEqual(process.returncode, 0, error)
        updated, _ = profiles.save({"color": "coral"}, profile_id=saved["id"], expected_revision=revision, blocking=False)
        self.assertEqual(updated["color"], "coral")


if __name__ == "__main__":
    unittest.main()
