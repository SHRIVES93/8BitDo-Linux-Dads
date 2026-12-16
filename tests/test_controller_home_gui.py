"""Exercise real controller-label screens without applying hardware settings."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("DISPLAY"), "needs an X display")
class ControllerHomeTests(unittest.TestCase):
    def setUp(self):
        from src.button_buddy import config, gui

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.settings = Path(temporary.name) / "config"
        settings = patch.object(config, "CONFIG", self.settings)
        settings.start()
        self.addCleanup(settings.stop)
        self.root = gui.tk.Tk()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda kind, value, _trace: self.errors.append((kind, value))
        self.app = gui.App(self.root, None)
        self.home = self.app.controllers
        self.app.zoom.set_percent(100)
        self.root.update()

    def settle(self):
        self.root.update()
        self.assertEqual(self.errors, [])

    def create_label(self, name="Family room controller", color="blue", player="Player 1"):
        self.home.new_controller()
        self.home.choose_model("ultimate-3-mode")
        self.home.forward()
        self.home.nickname.set(name)
        self.home.color.set(color)
        self.home.player.set(player)
        self.home.save()
        self.settle()
        self.assertEqual(self.home.phase, "setup")
        return self.home.active_id

    def test_first_launch_presents_photos_without_writing_or_scanning(self):
        from src.button_buddy import controller_catalog, controller_profiles

        self.assertEqual(self.home.phase, "catalog")
        self.assertTrue(self.home.next.instate(["disabled"]))
        with patch.object(self.app, "run") as run:
            card = self.home.cards["ultimate-3-mode"]
            self.assertTrue(card.cget("image"))
            card.invoke()
            self.settle()
            self.assertIn("Selected", self.home.cards["ultimate-3-mode"].cget("text"))
            self.assertIn(controller_catalog.get("ultimate-3-mode")["name"],
                          self.home.cards["ultimate-3-mode"].cget("text"))
            self.home.forward()
            self.assertEqual(self.home.phase, "identity")
            self.assertEqual(set(controller_profiles.COLORS), {"mint", "blue", "violet", "coral", "amber", "pink"})
            run.assert_not_called()
        self.assertFalse(self.settings.exists())
        self.assertFalse(self.settings.with_name("controller-profiles.json").exists())

    def test_save_returns_to_photo_home_without_touching_hardware(self):
        from src.button_buddy import controller_profiles

        with patch.object(self.app, "run") as run:
            identity = self.create_label()
            self.home.show_library()
            self.settle()
            run.assert_not_called()
        saved, = controller_profiles.load()
        self.assertEqual(saved["id"], identity)
        self.assertEqual((saved["nickname"], saved["color"], saved["preferred_player"]),
                         ("Family room controller", "blue", 1))
        self.assertIsNone(saved["binding"])
        self.assertIsNone(saved["steam_player"])
        self.assertEqual(self.home.phase, "library")
        self.assertTrue(self.home.back.instate(["disabled"]))
        self.assertFalse(self.app.quick.pane.winfo_ismapped())
        self.assertFalse(self.settings.exists())

    def test_two_identical_models_keep_separate_labels(self):
        from src.button_buddy import controller_profiles

        first = self.create_label()
        second = self.create_label("Guest controller", "coral", "Player 2")
        self.assertNotEqual(first, second)
        saved = controller_profiles.load()
        self.assertEqual([item["model_id"] for item in saved], ["ultimate-3-mode"] * 2)
        self.assertEqual([(item["nickname"], item["color"], item["preferred_player"]) for item in saved],
                         [("Family room controller", "blue", 1), ("Guest controller", "coral", 2)])

    def test_search_and_model_changes_preserve_custom_names(self):
        self.home.query.set("Rare")
        self.settle()
        self.assertIn("ultimate-3-mode", self.home.cards)
        self.home.choose_model("ultimate-3-mode")
        self.home.choose_model("pro-3")
        self.assertEqual(self.home.nickname.get(), self.home.suggested_name("pro-3"))
        self.home.nickname.set("James’s controller")
        self.home.choose_model("micro")
        self.assertEqual(self.home.nickname.get(), "James’s controller")
        self.home.query.set("no-controller-with-this-name")
        self.settle()
        self.assertEqual(self.home.cards, {})
        self.home.choose_model("unknown")
        self.home.forward()
        self.assertEqual(self.home.phase, "identity")
        self.assertEqual(self.home.model_id, "unknown")

    def test_verification_filter_resets_paging_and_combines_with_search(self):
        from src.button_buddy import controller_catalog

        self.home.turn_page(1)
        self.assertEqual(self.home.page_number, 1)
        self.home.filter_menu.set("Verified")
        self.settle()
        self.assertEqual(self.home.page_number, 0)
        self.assertEqual(set(self.home.cards), {"ultimate-3-mode", "pro-3"})
        self.assertTrue(all("✓ Verified" in card.cget("text") for card in self.home.cards.values()))
        self.assertTrue(self.home.more_page.instate(["disabled"]))
        self.home.query.set("Rare")
        self.assertEqual(list(self.home.cards), ["ultimate-3-mode"])
        self.home.filter_menu.set("Unverified")
        self.assertEqual(self.home.cards, {})
        self.home.query.set("")
        self.home.turn_page(1)
        self.assertEqual(list(self.home.cards),
                         [item["id"] for item in controller_catalog.search(verified=False)[6:12]])
        self.assertFalse(any("✓ Verified" in card.cget("text") for card in self.home.cards.values()))
        self.home.filter_menu.set("All")
        self.settle()
        self.assertIn("ultimate-3-mode", self.home.cards)

    def test_rare_edition_preview_and_edits_keep_the_binding_and_steam_check(self):
        from src.button_buddy import controller_profiles

        self.home.cards["ultimate-3-mode"].invoke()
        self.home.forward()
        self.assertEqual(self.home.colorway.get(), "")
        standard = self.home.picture("ultimate-3-mode", small=True)
        rare = self.home.picture("ultimate-3-mode", "rare-40th", small=True)
        self.assertIsNot(rare, standard)
        choice = next(control for control in self.home.controls
                      if "text" in control.keys() and control.cget("text") == "Rare 40th Anniversary Edition")
        choice.invoke()
        self.settle()
        self.assertIn(str(rare), str(self.home.preview.cget("image")))
        self.home.binding = {"kind": "usb", "port": "1-9.2", "id": "2dc8:2031"}
        self.home.color.set("amber")
        self.home.player.set("Player 2")
        self.home.save()
        self.home.show_library()
        self.settle()
        card = self.home.body.winfo_children()[0]
        top = card.winfo_children()[0]
        photo, details = top.winfo_children()
        self.assertIn(str(self.home.picture("ultimate-3-mode", "rare-40th")), str(photo.cget("image")))
        self.assertTrue(any("Rare 40th Anniversary Edition\n✓ Verified" in label.cget("text")
                            for label in details.winfo_children()))
        self.home.show_steam(self.home.active_id)
        self.home.confirm_player()
        before, = controller_profiles.load()
        self.assertEqual(before["colorway"], "rare-40th")
        self.assertEqual(before["steam_player"], 2)
        self.home.edit(before["id"])
        self.assertEqual(self.home.colorway.get(), "rare-40th")
        self.home.colorway.set("white")
        self.assertIn(str(standard), str(self.home.preview.cget("image")))
        self.home.save()
        self.settle()
        self.assertEqual(controller_profiles.load(), [dict(before, colorway="white")])
        self.home.edit(before["id"])
        self.home.show_catalog()
        self.home.choose_model("pro-3")
        self.home.forward()
        self.assertEqual(self.home.colorway.get(), "")
        self.assertEqual(self.home.color.get(), "amber")

    def test_steam_player_changes_only_after_explicit_confirmation(self):
        from src.button_buddy import controller_profiles

        identity = self.create_label()
        with patch.object(self.app, "run") as run:
            self.home.show_steam(identity)
            self.home.steam_player.set("Player 3")
            self.settle()
            self.assertIsNone(controller_profiles.load()[0]["steam_player"])
            self.home.confirm_player()
            saved = controller_profiles.load()[0]
            self.assertEqual(saved["steam_player"], 3)
            self.assertEqual(saved["preferred_player"], 1)
            self.assertTrue(saved["steam_confirmed_at"].endswith("Z"))
            self.assertIn("Confirmed by you", self.home.steam_status.cget("text"))
            self.home.confirm_player(clear=True)
            self.assertIsNone(controller_profiles.load()[0]["steam_player"])
            run.assert_not_called()

    def test_name_and_color_keep_a_steam_check_but_player_change_clears_it(self):
        from src.button_buddy import controller_profiles

        identity = self.create_label()
        self.home.show_steam(identity)
        self.home.confirm_player()
        self.home.edit(identity)
        self.home.nickname.set("Chris’s controller")
        self.home.color.set("violet")
        self.home.save()
        self.assertEqual(controller_profiles.load()[0]["steam_player"], 1)
        self.home.edit(identity)
        self.home.player.set("Player 2")
        self.home.save()
        self.assertIsNone(controller_profiles.load()[0]["steam_player"])
        self.assertEqual(controller_profiles.load()[0]["preferred_player"], 2)

    def test_connect_links_exact_port_and_skip_rebinds_a_changed_choice(self):
        from src.button_buddy import controller_profiles
        from src.button_buddy.gui import quick_setup
        from tests.test_usb_wake_gui import device

        self.create_label()
        quick = self.app.quick
        self.app.run = lambda _label, work, done: done(work())
        with patch.object(quick_setup, "command", return_value=[device("1-9.1"), device("1-9.2")]), \
                patch.object(quick_setup.bluetooth, "connected_controllers", return_value=[]), \
                patch.object(quick.wake, "enable_setup") as enable, patch.object(quick, "check_tv"):
            quick.scan_devices()
            quick.device_table.selection_set("1-9.1")
            quick.select_device()
            quick.forward()
            self.assertEqual(quick.step, 1)
            self.assertEqual(controller_profiles.load()[0]["binding"],
                             {"kind": "usb", "port": "1-9.1", "id": "2dc8:2031"})
            enable.assert_not_called()
            quick.device_table.selection_set("1-9.2")
            quick.select_device()
            quick.skip_usb_wake()
            self.assertEqual(quick.step, 2)
            self.assertEqual(controller_profiles.load()[0]["binding"]["port"], "1-9.2")
            enable.assert_not_called()

    def test_failed_link_does_not_advance_or_apply_wake(self):
        from src.button_buddy import config, controller_profiles
        from src.button_buddy.gui import quick_setup
        from tests.test_usb_wake_gui import device

        self.create_label()
        quick = self.app.quick
        self.app.run = lambda _label, work, done: done(work())
        with patch.object(quick_setup, "command", return_value=[device()]), \
                patch.object(quick_setup.bluetooth, "connected_controllers", return_value=[]), \
                patch.object(quick.wake, "enable_setup") as enable:
            quick.scan_devices()
            quick.device_table.selection_set("1-9")
            quick.select_device()
            with patch.object(controller_profiles, "save", side_effect=config.SettingsConflict("Settings are busy")):
                quick.forward()
            self.assertEqual(quick.step, 0)
            self.assertIn("Settings are busy", quick.device_info.cget("text"))
            self.assertIsNone(controller_profiles.load()[0]["binding"])
            enable.assert_not_called()
            quick.return_home()
            self.settle()
            reload_button = next(control for control in self.home.controls
                                 if control.cget("text") == "Reload controller labels")
            self.assertTrue(reload_button.winfo_ismapped())
            reload_button.invoke()
            self.settle()
            self.assertEqual(self.home.phase, "library")

    def test_switching_profiles_discards_the_previous_setup_target_and_answers(self):
        first = self.create_label()
        second = self.create_label("Guest controller")
        self.home.start_setup(first)
        quick = self.app.quick
        quick.target = {"key": "1-9", "kind": "receiver", "port": "1-9", "id": "2dc8:2031",
                        "adapter": "", "hubs": ()}
        quick.target_connected = True
        quick.outcomes.answers["input"] = "yes"
        quick.plan = object()
        self.home.start_setup(second)
        self.assertIsNone(quick.target)
        self.assertFalse(quick.target_connected)
        self.assertIsNone(quick.plan)
        self.assertTrue(all(value is None for value in quick.outcomes.answers.values()))

    def test_stale_first_run_can_reload_without_overwriting_another_window(self):
        from src.button_buddy import controller_profiles

        self.home.choose_model("ultimate-3-mode")
        self.home.forward()
        self.home.nickname.set("Unsaved label")
        _, revision = controller_profiles.snapshot()
        controller_profiles.save({"model_id": "unknown", "nickname": "Other window", "color": "mint",
                                  "preferred_player": None, "binding": None}, expected_revision=revision)
        self.home.save()
        self.settle()
        self.assertEqual(self.home.phase, "identity")
        self.assertTrue(self.home.reload_button.winfo_ismapped())
        self.assertEqual([item["nickname"] for item in controller_profiles.load()], ["Other window"])
        self.home.reload_button.invoke()
        self.settle()
        self.assertEqual(self.home.phase, "library")
        self.assertEqual([item["nickname"] for item in self.home.records], ["Other window"])

    def test_invalid_profile_file_stays_untouched_and_customize_remains_available(self):
        path = self.settings.with_name("controller-profiles.json")
        original = b'{"profiles": broken'
        path.write_bytes(original)
        self.home.reload()
        self.settle()
        self.assertIsNone(self.home.revision)
        self.assertTrue(self.home.reload_button.winfo_ismapped())
        self.home.choose_model("unknown")
        self.home.forward()
        self.home.save()
        self.assertEqual(path.read_bytes(), original)
        self.app.open_settings("USB & receiver")
        self.settle()
        self.assertTrue(self.app.pages["USB & receiver"].winfo_ismapped())

    def test_busy_profile_lock_reports_an_error_and_allows_a_retry(self):
        from src.button_buddy import config, controller_profiles

        self.home.choose_model("ultimate-3-mode")
        self.home.forward()
        with patch.object(controller_profiles, "save", side_effect=config.SettingsConflict("Setup is busy")) as save:
            self.home.save()
            self.assertFalse(save.call_args.kwargs["blocking"])
        self.settle()
        self.assertEqual(self.home.phase, "identity")
        self.assertIn("Setup is busy", self.home.problem.cget("text"))
        self.assertFalse(self.settings.with_name("controller-profiles.json").exists())
        self.home.save()
        self.settle()
        self.assertEqual(self.home.phase, "setup")
        self.assertEqual(len(controller_profiles.load()), 1)

    def test_created_label_survives_unavailable_post_write_snapshot_and_retry(self):
        from src.button_buddy import controller_profiles

        self.home.choose_model("ultimate-3-mode")
        self.home.forward()
        self.home.nickname.set("Family room controller")
        before = controller_profiles.snapshot()
        # The mutation still reads its real revision before writing. A second
        # refresh would fail after the data has already been committed.
        with patch.object(controller_profiles, "snapshot", side_effect=[before, OSError("Refresh unavailable")]):
            self.home.save()
            self.settle()
        saved, = controller_profiles.load()
        self.assertEqual(self.home.phase, "setup")
        self.assertEqual(self.home.active_id, saved["id"])
        self.assertEqual(self.home.editing_id, saved["id"])
        self.assertFalse(self.home.problem.winfo_ismapped())
        self.assertEqual((self.home.records, self.home.revision), controller_profiles.snapshot())
        # Repeating the save must edit the committed ID instead of creating a
        # duplicate when a caller retries after an uncertain UI response.
        self.home.save()
        self.settle()
        self.assertEqual(controller_profiles.load(), [saved])
        self.assertEqual(self.home.records, [saved])

    def test_edit_and_steam_confirmation_use_committed_results_without_refresh(self):
        from src.button_buddy import controller_profiles

        identity = self.create_label()
        self.home.edit(identity)
        self.home.nickname.set("Chris’s controller")
        before = controller_profiles.snapshot()
        with patch.object(controller_profiles, "snapshot", side_effect=[before, OSError("Refresh unavailable")]):
            self.home.save()
            self.settle()
        self.assertEqual(self.home.phase, "library")
        self.assertEqual(self.home.records[0]["nickname"], "Chris’s controller")
        self.assertEqual((self.home.records, self.home.revision), controller_profiles.snapshot())
        self.assertFalse(self.home.problem.winfo_ismapped())
        self.home.show_steam(identity)
        self.home.steam_player.set("Player 3")
        for clear in (False, True):
            with self.subTest(clear=clear):
                before = controller_profiles.snapshot()
                with patch.object(controller_profiles, "snapshot", side_effect=[before, OSError("Refresh unavailable")]):
                    self.home.confirm_player(clear=clear)
                    self.settle()
                self.assertEqual((self.home.records, self.home.revision), controller_profiles.snapshot())
                self.assertEqual(self.home.records[0]["steam_player"], None if clear else 3)
                self.assertFalse(self.home.problem.winfo_ismapped())
                self.assertIn("Not checked" if clear else "Last checked as Player 3", self.home.steam_status.cget("text"))

    def test_link_uses_committed_binding_without_a_post_write_snapshot(self):
        from src.button_buddy import controller_profiles
        from tests.test_usb_wake_gui import device

        identity = self.create_label()
        self.app.quick.devices = {"1-9.2": device("1-9.2")}
        before = controller_profiles.snapshot()
        with patch.object(controller_profiles, "snapshot", side_effect=[before, OSError("Refresh unavailable")]), \
                patch.object(self.app, "run") as run:
            self.assertTrue(self.home.link_target({"key": "1-9.2"}))
            self.settle()
            run.assert_not_called()
        self.assertEqual(self.home.active_id, identity)
        self.assertEqual(self.home.records[0]["binding"], {"kind": "usb", "port": "1-9.2", "id": "2dc8:2031"})
        self.assertEqual((self.home.records, self.home.revision), controller_profiles.snapshot())
        self.assertNotIn("Connection was not linked", self.app.status.cget("text"))

    def test_deleted_label_stays_removed_when_a_post_write_refresh_is_unavailable(self):
        from src.button_buddy import controller_profiles

        identity = self.create_label()
        self.home.edit(identity)
        before = controller_profiles.snapshot()
        with patch.object(controller_profiles, "snapshot", side_effect=[before, OSError("Refresh unavailable")]), \
                patch("src.button_buddy.gui.controllers.messagebox.askyesno", return_value=True):
            self.home.remove()
            self.settle()
        self.assertEqual(controller_profiles.load(), [])
        self.assertEqual((self.home.records, self.home.revision), controller_profiles.snapshot())
        self.assertIsNone(self.home.active_id)
        self.assertIsNone(self.home.editing_id)
        self.assertEqual(self.home.phase, "catalog")
        self.assertFalse(self.home.problem.winfo_ismapped())

    def test_steam_launch_reenables_navigation_after_the_worker_finishes(self):
        from src.button_buddy.gui import quick_setup

        identity = self.create_label()
        self.home.show_steam(identity)
        with ThreadPoolExecutor(max_workers=1) as worker, \
                patch.object(quick_setup, "command", return_value="Steam requested") as command:
            self.app.worker = worker
            self.assertTrue(self.app.quick.launch())
            self.assertTrue(self.app.busy)
            self.assertTrue(self.home.next.instate(["disabled"]))
            deadline = time.monotonic() + 5
            while self.app.busy and time.monotonic() < deadline:
                self.root.update()
                time.sleep(0.01)
            self.assertFalse(self.app.busy)
            self.assertFalse(self.home.next.instate(["disabled"]))
            command.assert_called_once_with("play")
            self.app.worker = None
        self.settle()

    def test_zoom_preserves_identity_choices_and_compact_cards_show_full_model(self):
        from src.button_buddy import controller_catalog

        self.root.geometry("760x610")
        self.home.choose_model("ultimate-3-mode")
        self.settle()
        card = self.home.cards["ultimate-3-mode"]
        self.home.content.reveal(card)
        self.settle()
        self.assertIn(controller_catalog.get("ultimate-3-mode")["name"], card.cget("text"))
        self.assertLessEqual(card.winfo_height(), self.home.content.canvas.winfo_height())
        self.assertTrue(card.cget("image"))
        self.home.forward()
        self.home.nickname.set("Family room")
        self.home.color.set("amber")
        self.home.player.set("Player 4")
        for percent in (100, self.app.zoom.tv, 200, 400):
            with self.subTest(zoom=percent):
                self.app.zoom.set_percent(percent)
                self.settle()
                self.assertEqual((self.home.nickname.get(), self.home.color.get(), self.home.player.get()),
                                 ("Family room", "amber", "Player 4"))
