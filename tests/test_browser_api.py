"""Browser boundary regressions with real revisions/receipts and mocked hardware."""
from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from src.button_buddy import (api, bluetooth, browser_api as web, config, controller_profiles, decky,
                              dependencies, display, doctor, operations, quicksetup, reconnect,
                              session, shortcut, startup, steam, usb, verification, wake)


USB_TARGET = {"kind": "usb", "port": "1-2.3", "id": "2dc8:2031"}
BT_TARGET = {"kind": "bluetooth", "adapter": "hci0", "address": "AA:BB:CC:DD:EE:FF"}


def request(action, **parameters):
    return {"api_version": 1, "action": action, "parameters": parameters}


class BrowserApiTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory(prefix="browser api ")))
        self.stack.enter_context(patch.dict(os.environ, {
            "WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0", "XDG_CURRENT_DESKTOP": "KDE",
            "XDG_SESSION_TYPE": "wayland", "XDG_SESSION_ID": "2",
        }))
        self.mock(config, "CONFIG", self.root / "preferences/config")
        self.mock(reconnect, "DIRECTORY", self.root / "units")
        self.mock(startup, "track_change", side_effect=self.transaction)
        self.uid = self.mock(web.os, "getuid", return_value=os.getuid() or 1000)
        self.euid = self.mock(web.os, "geteuid", return_value=os.geteuid() or 1000)
        self.session_problem = self.mock(session, "desktop_problem", return_value=None)
        self.mock(api, "_display_available", return_value=True)
        self.mock(doctor, "_desktop", return_value="Plasma")
        self.parent = {"port": "1-2", "id": "05e3:0608", "kind": "hub", "wakeup": "disabled"}
        self.device = {**USB_TARGET, "kind": "receiver", "name": "Synthetic receiver", "wakeup": "disabled",
                       "drivers": ["xpad"], "inputs": ["event8"], "gamepads": ["event8"],
                       "xpad_candidate": False, "parents": [self.parent]}
        self.policy = {"state": "disabled", "saved_state": None, "persistent": False,
                       "managed": False, "manageable": True, "reason": "", "include_parents": False,
                       "managed_identity": None, "parents": [{**self.parent, "editable": True, "managed_by": []}]}
        self.usb_selected = self.mock(usb, "selected", side_effect=self.select_usb)
        self.usb_discover = self.mock(usb, "discover", side_effect=lambda **_: [deepcopy(self.device)])
        self.wake_status = self.mock(wake, "status", side_effect=lambda _: deepcopy(self.policy))
        self.shared_hubs = self.mock(wake.helper, "shared_hubs", return_value=[])
        self.bt_connected = self.mock(bluetooth, "connected_controllers", return_value=[])
        self.actions = self.mock(api, "_command")
        self.run = self.mock(web.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", ""))
        self.play = self.mock(steam, "launch_now")
        self.refresh = self.mock(display, "dpms_refresh")
        self.cycle = self.mock(display, "cycle")
        self.screens = {"HDMI-A-1": ("1", {"1": "1920x1080@60.00", "2": "1280x720@60.00"})}
        self.mock(display, "snapshot", side_effect=lambda: deepcopy(self.screens))
        self.mock(verification, "contexts", side_effect=lambda _target, checks: {
            check: {"complete": True, "synthetic": True} for check in checks})

    def mock(self, module, name, *args, **kwargs):
        return self.stack.enter_context(patch.object(module, name, *args, **kwargs))

    @staticmethod
    @contextmanager
    def transaction(**_kwargs):
        yield

    def select_usb(self, port, **_kwargs):
        if port != self.device["port"]:
            raise ValueError("No matching device")
        return deepcopy(self.device)

    def read(self, action, **parameters):
        return web.respond(request(action, **parameters))

    def mutate(self, action, **parameters):
        parameters.setdefault("operation_id", str(uuid4()))
        return web.respond(request(action, **parameters))

    def result(self, reply):
        self.assertTrue(reply["ok"], reply)
        return reply["result"]

    def error(self, reply, code):
        self.assertFalse(reply["ok"], reply)
        self.assertEqual(reply["error"]["code"], code, reply)

    def preview_wake(self, **changes):
        choices = {"target": USB_TARGET, "state": "enabled", "persistent": True, "parents": True, **changes}
        return choices, self.result(self.read("wake_preview", **choices))

    def fake_wake_plan(self, request):
        nodes = (wake.helper.Node(request["port"], request["identity"], "disabled", request["state"]),)
        if request["parents"]:
            nodes += (wake.helper.Node(self.parent["port"], self.parent["id"], "disabled", "enabled"),)
        return {"request": request, "old": None, "olds": [], "records": [], "nodes": nodes,
                "changes": [(node, node.desired) for node in nodes], "path": self.root / "rules/test.rules"}

    def test_read_surface_has_no_tk_dependency_or_implicit_storage_write(self):
        before = set(sys.modules)
        data = self.result(self.read("catalog"))
        self.assertGreater(len(data["controllers"]), 20)
        self.assertEqual(len(data["colors"]), 6)
        photos = {item["id"]: item["image"] for item in data["controllers"]}
        self.assertIn("nso-snes", photos)
        self.assertIn("pro-3", photos)
        for model, path in photos.items():
            self.assertEqual(path, f"/assets/controllers/{model}.png")
        self.assertIsNone(data["unknown"]["image"])
        self.assertEqual(data["unknown"]["id"], "unknown")
        self.assertEqual(self.result(self.read("profiles"))["profiles"], [])
        self.result(self.read("settings_get"))
        self.assertFalse(config.CONFIG.parent.exists())
        self.assertFalse(any(name.startswith("tkinter") for name in set(sys.modules) - before))

    def test_mutations_require_valid_operation_id_and_reads_reject_it(self):
        self.error(self.read("steam_launch"), "operation_id_required")
        for value in ("../receipt", "", str(uuid4()).upper(), 7):
            self.error(self.read("steam_launch", operation_id=value), "invalid_operation_id")
        self.error(self.read("profiles", operation_id=str(uuid4())), "invalid_request")
        self.play.assert_not_called()
        self.assertFalse(config.CONFIG.parent.exists())

    def test_optional_decky_check_is_explicit_read_only_and_separate_from_readiness(self):
        report = {"loader": {"state": "missing"}, "plugin": {"state": "unknown"}}
        probe = self.mock(decky, "report", return_value=report)
        self.mock(decky, "describe", return_value="Optional Decky Loader is not installed.")
        self.mock(doctor, "report", return_value={})
        self.mock(doctor, "repairs", return_value=[])
        self.result(self.read("system_checks"))
        probe.assert_not_called()
        self.assertEqual(self.result(self.read("decky_check")), {
            "report": report, "summary": "Optional Decky Loader is not installed."})
        probe.assert_called_once_with()
        self.error(self.read("decky_check", install=True), "invalid_request")
        self.error(self.read("decky_check", operation_id=str(uuid4())), "invalid_request")
        self.assertFalse(config.CONFIG.parent.exists())
        self.actions.assert_not_called()

    def test_normal_user_gate_precedes_storage_and_hardware(self):
        for uid, euid in ((0, 0), (1000, 0), (1001, 1000)):
            self.uid.return_value, self.euid.return_value = uid, euid
            self.error(self.mutate("steam_launch"), "wrong_user")
        self.play.assert_not_called()
        self.assertFalse(config.CONFIG.parent.exists())

    def test_unknown_or_malformed_envelopes_cannot_claim_receipts(self):
        for payload in (None, [], {}, {**request("profiles"), "extra": "bad"}, request([], command="sh"),
                        {**request("profiles"), "api_version": True}, request("unknown"),
                        request("catalog", query="a" * web.MAX_REQUEST)):
            reply = web.respond(payload)
            self.assertFalse(reply["ok"], payload)
        self.assertFalse(config.CONFIG.parent.exists())

    def test_complete_error_and_success_envelopes_replay_without_actions(self):
        operation_id = str(uuid4())
        first = self.mutate("steam_launch", operation_id=operation_id)
        self.assertEqual(self.mutate("steam_launch", operation_id=operation_id), first)
        self.play.assert_called_once_with()
        receipt = self.result(self.read("operation_status", id=operation_id))
        self.assertEqual(receipt["state"], "completed")
        self.assertEqual(receipt["result"], {key: value for key, value in first.items() if key != "operation"})
        self.error(self.mutate("steam_launch", operation_id=operation_id, target=USB_TARGET), "operation_conflict")
        bad_id = str(uuid4())
        failed = self.mutate("suspend", operation_id=bad_id, confirm=False)
        self.error(failed, "confirmation_required")
        self.assertEqual(self.mutate("suspend", operation_id=bad_id, confirm=False), failed)
        self.assertEqual(self.result(self.read("operation_status", id=bad_id))["result"]["error"]["code"], "confirmation_required")
        self.run.assert_not_called()

    def test_core_mutations_use_dispatch_once_without_nested_ledger(self):
        execute = self.mock(operations, "execute", wraps=operations.execute)
        self.result(self.mutate("listener", enabled=False))
        self.actions.assert_called_once_with("disable")
        self.assertEqual(execute.call_count, 1)
        self.assertNotIn("operation_id", execute.call_args.args[1]["parameters"])

    def test_browser_discovery_recovers_admitted_operation_without_browser_storage(self):
        operation_id = str(uuid4())
        self.assertTrue(operations.browser_admit(operation_id, request("steam_launch")))
        found = self.result(self.read("operation_list", limit=1))
        self.assertEqual(found["operations"][0]["operation_id"], operation_id)
        self.assertEqual(found["operations"][0]["action"], "steam_launch")
        self.assertEqual(found["operations"][0]["state"], "not_found")
        self.result(self.mutate("steam_launch", operation_id=operation_id))
        found = self.result(self.read("operation_list"))
        self.assertEqual(found["operations"][0]["state"], "completed")
        self.assertNotIn("result", found["operations"][0])
        self.play.assert_called_once_with()

    def test_ack_is_confirmed_idempotent_bookkeeping_without_a_new_receipt(self):
        operation_id = str(uuid4())
        operations.browser_admit(operation_id, request("steam_launch"))
        self.result(self.mutate("steam_launch", operation_id=operation_id))
        original = operations.query(operation_id)
        execute = self.mock(operations, "execute", wraps=operations.execute)
        self.error(self.read("operation_ack", id=operation_id, confirm=False), "confirmation_required")
        self.assertEqual(len(self.result(self.read("operation_list"))["operations"]), 1)
        self.error(self.mutate("operation_ack", id=operation_id, confirm=True), "invalid_request")
        reply = self.result(self.read("operation_ack", id=operation_id, confirm=True))
        self.assertEqual(reply, {"operation_id": operation_id, "acknowledged": True, "state": "completed"})
        self.assertEqual(self.result(self.read("operation_list"))["operations"], [])
        self.assertEqual(operations.query(operation_id), original)
        self.assertEqual(self.result(self.read("operation_ack", id=operation_id, confirm=True)), reply)
        execute.assert_not_called()
        self.assertEqual(web.BOOKKEEPING_ACTIONS, {"operation_ack"})
        self.assertFalse(web.BOOKKEEPING_ACTIONS & (web.READ_ACTIONS | web.MUTATION_ACTIONS))

    def test_local_only_ack_succeeds_without_storage_and_still_requires_normal_user(self):
        operation_id = str(uuid4())
        result = self.result(self.read("operation_ack", id=operation_id, confirm=True))
        self.assertEqual(result["state"], "not_found")
        self.assertFalse(config.CONFIG.parent.exists())
        self.euid.return_value = 0
        self.error(self.read("operation_list"), "wrong_user")
        self.error(self.read("operation_ack", id=operation_id, confirm=True), "wrong_user")
        self.assertFalse(config.CONFIG.parent.exists())

    def test_extra_command_and_path_fields_fail_as_durable_errors(self):
        for action, params in (("steam_launch", {"command": "sh"}),
                               ("profile_save", {"changes": {"nickname": "Name"}, "revision": "a" * 64, "path": "/tmp/label"}),
                               ("dependencies_install", {"features": ["usb"], "review": "a" * 64,
                                                         "confirm": True, "packages": ["unreviewed"]})):
            reply = self.mutate(action, **params)
            self.error(reply, "invalid_request")
            self.assertEqual(reply["operation"]["state"], "completed")
        self.play.assert_not_called()
        self.run.assert_not_called()

    def test_catalog_status_and_colorway_queries_are_read_only(self):
        verified = self.result(self.read("catalog", verified=True))["controllers"]
        self.assertEqual({item["id"] for item in verified}, {"ultimate-3-mode", "pro-3"})
        self.assertTrue(all(item["verified"] for item in verified))
        self.assertTrue(all(not item["verified"] for item in
                            self.result(self.read("catalog", verified=False))["controllers"]))
        rare, = self.result(self.read("catalog", query="rare 40th", verified=True))["controllers"]
        self.assertEqual(rare["id"], "ultimate-3-mode")
        photos = {item["id"]: item["image"] for item in rare["colorways"]}
        self.assertEqual(photos["rare-40th"], "/assets/controllers/ultimate-3-mode-rare.png")
        self.assertEqual(self.result(self.read("catalog", query="rare", verified=False))["controllers"], [])
        for value in (1, None, "yes", [], {}):
            self.error(self.read("catalog", verified=value), "invalid_request")
        self.assertEqual(self.result(self.read("profiles"))["profiles"], [])
        self.run.assert_not_called()

    def test_legacy_rare_selector_and_finish_edits_preserve_the_binding(self):
        revision = self.result(self.read("profiles"))["revision"]
        saved = self.result(self.mutate("profile_save", revision=revision, changes={
            "model_id": "ultimate-3-mode-rare", "color": "amber", "binding": USB_TARGET}))
        item = saved["profile"]
        self.assertEqual((item["model_id"], item["colorway"]), ("ultimate-3-mode", "rare-40th"))
        for change in ({"verified": True}, {"colorway": "orange"}):
            result = self.mutate("profile_save", revision=saved["revision"], id=item["id"], changes=change)
            self.assertFalse(result["ok"])
        edited = self.result(self.mutate("profile_save", revision=saved["revision"], id=item["id"],
                                         changes={"colorway": "jade"}))["profile"]
        self.assertEqual(edited, dict(item, colorway="jade"))
        self.assertEqual(edited["binding"], USB_TARGET)
        self.run.assert_not_called()

    def test_profiles_roundtrip_revisions_exact_binding_and_manual_steam_observation(self):
        revision = self.result(self.read("profiles"))["revision"]
        saved = self.result(self.mutate("profile_save", revision=revision, changes={
            "nickname": "Blue controller", "model_id": "pro-2", "color": "blue", "preferred_player": 2,
            "binding": USB_TARGET}))
        profile_id, current = saved["profile"]["id"], saved["revision"]
        self.error(self.mutate("profile_save", id=profile_id, revision=revision,
                               changes={"nickname": "Stale edit"}), "settings_conflict")
        observed = self.result(self.mutate("profile_steam_player", id=profile_id, revision=current, player=3, confirm=True))
        self.assertEqual(observed["profile"]["steam_player"], 3)
        self.assertRegex(observed["profile"]["steam_confirmed_at"], r"^\d{4}-.*Z$")
        updated = self.result(self.mutate("profile_save", id=profile_id, revision=observed["revision"],
                                         changes={"preferred_player": 4}))
        self.assertIsNone(updated["profile"]["steam_player"])
        self.result(self.mutate("profile_delete", id=profile_id, revision=updated["revision"], confirm=True))
        self.assertEqual(self.result(self.read("profiles"))["profiles"], [])
        self.run.assert_not_called()

    def test_profile_binding_rejects_replacement_or_client_metadata(self):
        revision = self.result(self.read("profiles"))["revision"]
        self.device["id"] = "2dc8:ffff"
        self.error(self.mutate("profile_save", revision=revision, changes={"binding": USB_TARGET}), "device_changed")
        self.error(self.mutate("profile_save", revision=revision,
                               changes={"binding": {**USB_TARGET, "name": "Trust me"}}), "invalid_request")
        self.assertEqual(controller_profiles.load(), [])

    def test_bluetooth_binding_uses_address_and_radio_not_shared_usb_adapter(self):
        self.bt_connected.return_value = [{"adapter": "hci1", "address": BT_TARGET["address"], "name": "Other radio"}]
        revision = self.result(self.read("profiles"))["revision"]
        self.error(self.mutate("profile_save", revision=revision, changes={"binding": BT_TARGET}), "device_changed")
        self.bt_connected.return_value = [{"adapter": "hci0", "address": BT_TARGET["address"], "name": "Selected controller"}]
        saved = self.result(self.mutate("profile_save", revision=revision, changes={"binding": BT_TARGET}))
        self.assertEqual(saved["profile"]["binding"], BT_TARGET)

    def test_discovery_distinguishes_unavailable_sources_and_links_actual_radio(self):
        self.device.update(kind="bluetooth", id="8087:0033")
        self.bt_connected.return_value = [{"adapter": "hci0", "address": BT_TARGET["address"],
                                          "name": "Controller", "usb_port": self.device["port"],
                                          "usb_id": self.device["id"], "paired": True, "connected": True,
                                          "trusted": False, "wake_allowed": False}]
        found = self.result(self.read("devices", all=True))
        self.assertEqual(found["bluetooth"][0]["wake_target"], found["usb"][0]["target"])
        self.assertEqual(found["bluetooth"][0]["target"], BT_TARGET)
        self.assertIs(found["bluetooth"][0]["wake_allowed"], False)
        self.assertIs(web._resolve_target(BT_TARGET)["wake_allowed"], False)
        self.usb_discover.side_effect = RuntimeError("USB unavailable")
        found = self.result(self.read("devices"))
        self.assertEqual(len(found["bluetooth"]), 1)
        self.assertIsNone(found["bluetooth"][0]["wake_target"])
        self.assertIn("USB unavailable", found["problems"][0])

    def test_setup_review_rebuilds_plan_and_rejects_any_environment_change(self):
        plan = quicksetup.Plan(port=USB_TARGET["port"], identity=USB_TARGET["id"],
                               expected_id=USB_TARGET["id"], actions=["Enable the selected watcher"])
        check = self.mock(quicksetup, "check", side_effect=lambda *args, **kwargs: deepcopy(plan))
        apply = self.mock(quicksetup, "apply", side_effect=lambda current: current)
        reviewed = self.result(self.read("setup_check", target=USB_TARGET))
        self.assertEqual(reviewed["actions"], plan.actions)
        self.result(self.mutate("setup_apply", target=USB_TARGET, review=reviewed["review"], confirm=True))
        apply.assert_called_once()
        self.assertIsNot(apply.call_args.args[0], plan)
        check.assert_called_with(USB_TARGET["port"], expected_id=USB_TARGET["id"])
        plan.actions.append("New change not reviewed")
        self.error(self.mutate("setup_apply", target=USB_TARGET, review=reviewed["review"], confirm=True), "review_changed")
        plan.actions.pop()
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-other"}):
            self.error(self.mutate("setup_apply", target=USB_TARGET, review=reviewed["review"], confirm=True), "review_changed")
        self.assertEqual(apply.call_count, 1)

    def test_setup_reports_saved_pro3_shortcuts_for_the_selected_receiver(self):
        target = {**USB_TARGET, "id": "2dc8:310b"}
        self.device.update(id=target["id"], name="8BitDo Pro 3 Receiver")
        plan = quicksetup.Plan(port=target["port"], identity=target["id"])
        self.mock(quicksetup, "check", return_value=plan)
        for layout in ("xinput", "switch", ""):
            plan.pro3_layout = layout
            result = self.result(self.read("setup_check", target=target))
            self.assertIs(result["pro3_layout_saved"], bool(layout))

    def test_setup_does_not_accept_serialized_plan_or_substitute_matching_receiver(self):
        apply = self.mock(quicksetup, "apply")
        self.error(self.mutate("setup_apply", target=USB_TARGET, review="a" * 64, confirm=True, plan={}), "invalid_request")
        self.device["port"] = "1-2.4"
        self.error(self.mutate("setup_apply", target=USB_TARGET, review="a" * 64, confirm=True), "device_changed")
        apply.assert_not_called()

    def test_unsupported_tv_target_returns_blocker_and_never_calls_automatic_setup(self):
        check = self.mock(quicksetup, "check")
        self.bt_connected.return_value = [{"adapter": "hci0", "address": BT_TARGET["address"], "name": "Controller"}]
        result = self.result(self.read("setup_check", target=BT_TARGET))
        self.assertFalse(result["ready"])
        self.assertTrue(result["blockers"])
        check.assert_not_called()

    def test_pro3_receiver_trial_is_temporary_and_never_replaces_a_policy(self):
        self.device.update(name="8BitDo Pro 3 Receiver", id="2dc8:3109", gamepads=[])
        target = {**USB_TARGET, "id": self.device["id"]}
        self.mock(wake.helper, "plan", side_effect=self.fake_wake_plan)
        self.mock(wake, "_installed_helper", return_value=Path("/usr/libexec/button-buddy-wake-helper"))
        self.mock(wake, "_binary", return_value="/usr/bin/python3")

        def authorize(command, graphical, data):
            sent = json.loads(data)
            self.assertTrue(graphical)
            self.assertEqual((sent["port"], sent["identity"]), (target["port"], target["id"]))
            self.assertFalse(sent["persistent"] or sent["parents"] or sent["replace"])
            self.device["wakeup"] = "enabled"
            self.policy.update(state="enabled", saved_state="enabled", managed=True, managed_identity=target["id"])
            return "done"

        grant = self.mock(wake, "_authorize", side_effect=authorize)
        choices, preview = self.preview_wake(target=target, receiver_only=True, persistent=False, parents=False)
        self.assertEqual(preview["plan"]["changes"], [
            {"port": target["port"], "id": target["id"], "state": "enabled"}])
        for change in ({"parents": True}, {"persistent": True}, {"undo": True},
                       {"state": "disabled"}, {"receiver_only": 1}):
            self.error(self.read("wake_preview", **{**choices, **change}), "invalid_request")
        for field, changed in (("id", "2dc8:310b"), ("name", "Other receiver"),
                               ("wakeup", "unavailable"), ("wakeup", "unreadable")):
            with patch.dict(self.device, {field: changed}):
                self.error(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True),
                           "device_changed")
        with patch.dict(self.policy, managed=True):
            self.error(self.read("wake_preview", **choices), "device_changed")
        grant.assert_not_called()
        result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
        self.assertTrue(result["verified"])
        grant.assert_called_once()

    def shared_hub_fixture(self):
        self.device.update(name="8BitDo Pro 3 Receiver", port="1-1", id="2dc8:310b",
                           wakeup="unavailable", parents=[])
        self.policy.update(manageable=False)
        hub = {"key": "0000:00:14.0-0x8086-0xa36d", "hub": "usb1", "state": "disabled",
               "original": "disabled", "managed": False, "ports": ["1-1"]}
        self.shared_hubs.return_value = [hub]
        self.mock(wake.helper, "_direct_receiver", side_effect=lambda *_: self.device["name"].casefold())
        self.mock(wake.helper, "_root_key", return_value=hub["key"])
        self.mock(wake.helper, "current", side_effect=lambda *_: hub["state"])
        self.mock(wake.helper, "_shared_original", side_effect=lambda _: hub["original"] if hub["managed"] else None)
        self.mock(wake, "_installed_helper", return_value=Path("/usr/libexec/button-buddy-wake-helper"))
        self.mock(wake, "_binary", return_value="/usr/bin/python3")
        return hub, {"shared_hub": hub["key"], "target": {"kind": "usb", "port": "1-1", "id": "2dc8:310b"}}

    def test_shared_hub_is_separate_from_receiver_and_restores_without_receiver(self):
        hub, choices = self.shared_hub_fixture()
        self.assertEqual(self.result(self.read("devices"))["shared_hubs"], [hub])

        def authorize(command, graphical, data):
            self.assertTrue(graphical)
            sent = json.loads(data)
            self.assertEqual(sent["key"], hub["key"])
            self.assertEqual(sent["original"], "disabled")
            self.assertNotIn("parents", sent)
            if sent["action"] == "shared_enable":
                self.assertEqual(sent["port"], "1-1")
                hub.update(managed=True, state="enabled")
            else:
                self.assertEqual(sent["action"], "shared_restore")
                self.assertEqual(sent["port"], "")
                hub.update(managed=False, state="disabled")

        grant = self.mock(wake, "_authorize", side_effect=authorize)
        preview = self.result(self.read("wake_preview", **choices))
        self.assertIn("usb1", preview["summary"])
        grant.assert_not_called()
        result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
        self.assertTrue(result["verified"])
        hub.update(ports=[])
        self.usb_selected.reset_mock()
        restore = {"shared_hub": hub["key"], "undo": True}
        preview = self.result(self.read("wake_preview", **restore))
        self.assertIn("disabled", preview["summary"])
        result = self.result(self.mutate("wake_apply", **restore, review=preview["review"], confirm=True))
        self.assertTrue(result["verified"])
        self.assertEqual(grant.call_count, 2)
        self.usb_selected.assert_not_called()

    def test_adapter_hub_uses_the_exact_product_and_requires_a_fresh_review(self):
        hub, choices = self.shared_hub_fixture()
        grant = self.mock(wake, "_authorize")
        self.device.update(id="2dc8:3106", name="8BitDo Receiver", kind="controller")
        choices["target"]["id"] = self.device["id"]
        preview = self.result(self.read("wake_preview", **choices))
        self.assertIn("8BitDo Receiver", preview["summary"])
        apply = {**choices, "review": preview["review"], "confirm": True}
        self.error(self.mutate("wake_apply", **{**apply, "confirm": False}), "confirmation_required")
        for changes in ({"name": "8BitDo Ultimate Wireless Controller for PC"}, {"kind": "hub"},
                        {"kind": "bluetooth"}, {"id": "2dc8:3107"}, {"gamepads": []}):
            with self.subTest(changes=changes), patch.dict(self.device, changes):
                self.error(self.mutate("wake_apply", **apply), "device_changed")
        with patch.dict(self.device, name="8BitDo Wireless Adapter"):
            self.error(self.mutate("wake_apply", **apply), "review_changed")
        grant.assert_not_called()
        grant.side_effect = lambda *_: hub.update(state="enabled", managed=True)
        self.assertTrue(self.result(self.mutate("wake_apply", **apply))["verified"])
        grant.assert_called_once()

    def test_shared_hub_requires_its_own_confirmation_and_fresh_review(self):
        hub, choices = self.shared_hub_fixture()
        grant = self.mock(wake, "_authorize")
        for extra in ({"receiver_only": True}, {"parents": True}, {"persistent": False},
                      {"undo": True}, {"shared_hub": False}, {"original": "enabled"}):
            self.error(self.read("wake_preview", **{**choices, **extra}), "invalid_request")
        preview = self.result(self.read("wake_preview", **choices))
        apply = {**choices, "review": preview["review"], "confirm": True}
        self.error(self.mutate("wake_apply", **{**apply, "confirm": False}), "confirmation_required")
        self.session_problem.return_value = "Remote desktop"
        self.error(self.mutate("wake_apply", **apply), "session_unavailable")
        self.session_problem.return_value = None
        hub.update(state="enabled", original="enabled")
        self.error(self.mutate("wake_apply", **apply), "review_changed")
        self.device.update(id="2dc8:3109")
        self.error(self.mutate("wake_apply", **apply), "device_changed")
        grant.assert_not_called()

    def test_shared_hub_verification_needs_both_live_flag_and_saved_rule(self):
        hub, choices = self.shared_hub_fixture()
        for change in ({"state": "enabled"}, {"managed": True}):
            hub.update(state="disabled", managed=False)
            preview = self.result(self.read("wake_preview", **choices))
            with patch.object(wake, "_authorize", side_effect=lambda *_: hub.update(change)):
                result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
            self.assertFalse(result["verified"])

    def test_wake_review_rejects_changed_hub_path_before_authorization(self):
        self.mock(wake.helper, "plan", side_effect=self.fake_wake_plan)
        authorize = self.mock(wake, "_authorize")
        choices, preview = self.preview_wake()
        self.parent["id"] = "05e3:0610"
        self.device["parents"] = [self.parent]
        self.error(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True), "review_changed")
        authorize.assert_not_called()

    def test_wake_apply_sends_narrow_helper_request_and_checks_live_saved_states(self):
        self.mock(wake.helper, "plan", side_effect=self.fake_wake_plan)
        installed = self.mock(wake, "_installed_helper", return_value=Path("/usr/libexec/button-buddy-wake-helper"))
        self.mock(wake, "_binary", return_value="/usr/bin/python3")

        def authorize(command, graphical, data):
            self.assertEqual(command, ["/usr/bin/python3", "-I", "-S", "/usr/libexec/button-buddy-wake-helper"])
            self.assertTrue(graphical)
            value = json.loads(data)
            self.assertEqual(value["identity"], USB_TARGET["id"])
            self.assertEqual(value["topology"], [["1-2", "05e3:0608"]])
            self.device["wakeup"] = "enabled"
            self.policy.update(state="enabled", saved_state="enabled", managed=True,
                               managed_identity=USB_TARGET["id"], persistent=True, include_parents=True)
            self.policy["parents"][0]["wakeup"] = "enabled"
            return "Applied"

        self.mock(wake, "_authorize", side_effect=authorize)
        choices, preview = self.preview_wake()
        result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
        self.assertTrue(result["verified"])
        installed.assert_called_once_with(True)
        self.assertNotIn("path", preview["plan"])

    def test_wake_success_exit_without_confirmed_policy_is_not_verified(self):
        self.mock(wake.helper, "plan", side_effect=self.fake_wake_plan)
        self.mock(wake, "_installed_helper", return_value=Path("/usr/libexec/button-buddy-wake-helper"))
        self.mock(wake, "_binary", return_value="/usr/bin/python3")
        self.mock(wake, "_authorize", return_value="done")
        choices, preview = self.preview_wake()
        result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
        self.assertFalse(result["verified"])
        self.assertIn("could not be verified", result["message"])

    def test_wake_for_replaced_device_is_rejected_and_restore_checks_saved_identity(self):
        authorize = self.mock(wake, "_authorize")
        self.device["id"] = "2dc8:ffff"
        self.error(self.read("wake_preview", target=USB_TARGET, state="enabled", persistent=True, parents=True), "device_changed")
        self.mock(wake.helper, "read_journal", return_value=None)
        self.mock(wake.helper, "records", return_value=[])
        self.error(self.read("wake_preview", target=USB_TARGET, state="enabled", persistent=False,
                             parents=False, undo=True), "action_failed")
        authorize.assert_not_called()

    def test_existing_binary_wake_records_are_reviewed_without_exporting_rule_bytes(self):
        node = wake.helper.Node(USB_TARGET["port"], USB_TARGET["id"], "disabled", "enabled")
        saved = wake.helper.Record(self.root / "owned.rules", (node,), b"owned rule contents\n")

        def existing(request):
            plan = self.fake_wake_plan(request)
            plan.update(old=saved, olds=[saved], records=[saved])
            return plan

        self.mock(wake.helper, "plan", side_effect=existing)
        choices, first = self.preview_wake()
        self.assertNotIn("owned rule contents", json.dumps(first))
        saved = saved._replace(data=b"different owned rule\n")
        second = self.result(self.read("wake_preview", **choices))
        self.assertNotEqual(first["review"], second["review"])

    def test_undo_restores_old_policy_without_substituting_replacement_device(self):
        self.device["id"] = "2dc8:ffff"
        node = wake.helper.Node(USB_TARGET["port"], USB_TARGET["id"], "disabled", "enabled")
        saved = wake.helper.Record(self.root / "owned.rules", (node,), b"owned\n")
        records = [saved]
        self.mock(wake.helper, "records", side_effect=lambda: list(records))
        self.mock(wake.helper, "read_journal", return_value=None)
        self.mock(wake.helper, "plan", side_effect=lambda request: {
            "request": request, "old": saved, "olds": [saved], "records": [saved],
            "nodes": (), "changes": [], "path": None})
        self.mock(wake, "_installed_helper", return_value=Path("/usr/libexec/button-buddy-wake-helper"))
        self.mock(wake, "_binary", return_value="/usr/bin/python3")

        def authorize(_command, graphical, data):
            value = json.loads(data)
            self.assertTrue(graphical)
            self.assertEqual(value["action"], "undo")
            self.assertEqual(value["identity"], USB_TARGET["id"])
            self.assertEqual(value["topology"], [])
            records.clear()
            return "Removed old policy; replacement unchanged"

        authorize = self.mock(wake, "_authorize", side_effect=authorize)
        choices, preview = self.preview_wake(undo=True, persistent=False, parents=False)
        result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
        self.assertTrue(result["verified"])
        self.assertIsNone(result["device"])
        self.assertEqual(self.device["wakeup"], "disabled")
        authorize.assert_called_once()

    def test_interrupted_wake_recovery_is_included_in_review_and_not_falsely_verified(self):
        pending = {"request": {"identity": USB_TARGET["id"]}, "state": "interrupted"}
        self.mock(wake.helper, "records", return_value=[])
        self.mock(wake.helper, "read_journal", return_value=pending)
        self.mock(wake.helper, "plan", side_effect=lambda request: {
            "request": request, "recovery": pending, "old": True, "nodes": (), "changes": []})
        self.mock(wake, "_installed_helper", return_value=Path("/usr/libexec/button-buddy-wake-helper"))
        self.mock(wake, "_binary", return_value="/usr/bin/python3")
        self.mock(wake, "_authorize", return_value="success exit")
        self.policy.update(managed=True, reason="Interrupted change remains")
        choices, preview = self.preview_wake(undo=True, persistent=False, parents=False)
        self.assertTrue(preview["plan"]["recovery"])
        self.assertIn("Recover the interrupted", preview["summary"])
        result = self.result(self.mutate("wake_apply", **choices, review=preview["review"], confirm=True))
        self.assertFalse(result["verified"])

    def test_full_settings_revision_and_metadata_roundtrip(self):
        original = self.result(self.read("settings_get"))
        self.assertEqual({field["key"] for field in original["fields"]}, set(config.FIELDS))
        saved = self.result(self.mutate("settings_save", changes={"STEAM_CLIENT": "flatpak", "RESUME_DELAY": "12"},
                                       revision=original["settings_revision"]))
        self.assertEqual(saved["settings"]["STEAM_CLIENT"], "flatpak")
        self.assertEqual(saved["settings"]["RESUME_DELAY"], "12")
        self.error(self.mutate("settings_save", changes={"RESUME_DELAY": "8"},
                               revision=original["revision"]), "settings_conflict")
        self.assertEqual(config.load()["RESUME_DELAY"], "12")
        self.error(self.mutate("settings_save", changes={"STEAM_COMMAND": "/bin/sh"},
                               revision=saved["revision"]), "invalid_request")
        self.error(self.mutate("settings_save", changes={"RESUME_DELAY": 5},
                               revision=saved["revision"]), "invalid_request")

    def test_hdmi_diagnostics_only_run_on_a_parameterless_read(self):
        self.assertIn("display_diagnose", web.READ_ACTIONS)
        self.assertNotIn("display_diagnose", web.MUTATION_ACTIONS)
        sample = {"summary": "HDMI 1 · link connected", "window_minutes": 15}
        with patch.object(display, "diagnose", return_value=sample) as check, \
                patch.object(display, "dpms_refresh") as refresh, patch.object(display, "wake") as wake_display:
            self.result(self.read("settings_get"))
            self.error(self.read("display_diagnose", apply=True), "invalid_request")
            self.error(self.read("display_diagnose", target=USB_TARGET), "invalid_request")
            check.assert_not_called()
            self.assertEqual(self.result(self.read("display_diagnose")), sample)
            check.assert_called_once_with()
            refresh.assert_not_called()
            wake_display.assert_not_called()

    def test_hdmi_settings_need_explicit_risk_and_fresh_exact_display_plan(self):
        revision = self.result(self.read("settings_get"))["revision"]
        options = {"output": "HDMI-A-1", "temporary": "1280x720@60.00", "expected": "1920x1080@60.00"}
        preview = self.result(self.read("display_cycle_preview", **options))
        changes = {"REFRESH_DISPLAY_DPMS": "0", "WAKE_DISPLAY": "0", "REFRESH_DISPLAY_MODE": "1",
                   "KSCREEN_OUTPUT": options["output"], "KSCREEN_TEMP_MODE": options["temporary"],
                   "KSCREEN_RETURN_MODE": options["expected"]}
        self.error(self.mutate("settings_save", changes=changes, revision=revision), "confirmation_required")
        self.error(self.mutate("settings_save", changes=changes, revision=revision, accept_hdmi_risk=True), "review_required")
        self.assertFalse(config.CONFIG.exists())
        self.result(self.mutate("settings_save", changes=changes, revision=revision,
                                accept_hdmi_risk=True, display_review=preview["review"]))
        self.cycle.assert_called_once_with("HDMI-A-1", "1280x720@60.00", expected="1920x1080@60.00")
        self.assertEqual(config.load()["REFRESH_DISPLAY_MODE"], "1")

    def test_display_mode_change_invalidates_preview_and_runs_no_modeset(self):
        options = {"output": "HDMI-A-1", "temporary": "1280x720@60.00"}
        preview = self.result(self.read("display_cycle_preview", **options))
        self.screens["HDMI-A-1"][1]["3"] = "2560x1440@60.00"
        self.error(self.mutate("display_cycle", **options, review=preview["review"], confirm=True,
                               accept_hdmi_risk=True), "review_changed")
        self.cycle.assert_not_called()

    def test_display_cycle_uses_reviewed_timing_and_expected_restore(self):
        options = {"output": "HDMI-A-1", "temporary": "2"}
        preview = self.result(self.read("display_cycle_preview", **options))
        self.result(self.mutate("display_cycle", **options, review=preview["review"], confirm=True, accept_hdmi_risk=True))
        self.cycle.assert_called_once_with("HDMI-A-1", "1280x720@60.00", apply=True, expected="1920x1080@60.00")

    def test_prerequisite_install_uses_rederived_packages_and_rejects_stale_plan(self):
        report = {"ready": False, "can_install": True, "packages": ("bluez",), "summary": "Install BlueZ", "command": "private command"}
        check = self.mock(dependencies, "check", side_effect=lambda _features: deepcopy(report))
        install = self.mock(dependencies, "install")
        preview = self.result(self.read("dependencies_check", features=["bluetooth", "core"]))
        self.assertNotIn("command", preview)
        report["packages"] = ("bluez", "unexpected")
        self.error(self.mutate("dependencies_install", features=["bluetooth", "core"], review=preview["review"], confirm=True), "review_changed")
        install.assert_not_called()
        report["packages"] = ("bluez",)
        self.result(self.mutate("dependencies_install", features=["core", "bluetooth"], review=preview["review"], confirm=True))
        install.assert_called_once_with(["bluetooth", "core"], ("bluez",))
        self.assertGreaterEqual(check.call_count, 3)

    def test_prerequisite_and_bluetooth_choices_are_closed_sets(self):
        check = self.mock(dependencies, "check")
        for features in (["usb;sh"], [], ["usb", "usb"], "usb", [True]):
            self.error(self.read("dependencies_check", features=features), "invalid_request")
        self.error(self.mutate("bluetooth_scan", seconds=True), "invalid_request")
        self.error(self.mutate("bluetooth_connect", adapter="hci0/../../x", address=BT_TARGET["address"],
                               pair=True, trust=True, confirm=True), "invalid_request")
        check.assert_not_called()

    def test_scanning_or_pairing_different_default_radio_never_substitutes(self):
        self.mock(bluetooth, "_adapter", return_value="/org/bluez/hci1")
        self.mock(bluetooth, "_find", return_value=None)
        discovery = self.mock(bluetooth, "_discovery")
        self.error(self.mutate("bluetooth_scan", adapter="hci0", seconds=1), "adapter_changed")
        self.error(self.mutate("bluetooth_connect", adapter="hci0", address=BT_TARGET["address"],
                               pair=True, trust=True, confirm=True), "adapter_changed")
        discovery.assert_not_called()

    def test_bluetooth_pair_connect_and_trust_are_separate_confirmed_exact_actions(self):
        state = {"address": BT_TARGET["address"], "name": "Gamepad", "paired": False, "connected": False, "trusted": False}
        path = "/org/bluez/hci0/dev_AA_BB_CC_DD_EE_FF"
        self.mock(bluetooth, "_adapter", return_value="/org/bluez/hci0")
        self.mock(bluetooth, "_discovery", side_effect=lambda *_: self.transaction())
        self.mock(bluetooth.time, "sleep")
        find = self.mock(bluetooth, "_find", side_effect=lambda _radio, _address: (path, deepcopy(state)))

        def apply(device_path, operation, field, timeout):
            self.assertEqual(device_path, path)
            state[field] = True
            return deepcopy(state)

        action = self.mock(bluetooth, "_apply", side_effect=apply)
        self.error(self.mutate("bluetooth_connect", adapter="hci0", address=BT_TARGET["address"],
                               pair=False, trust=False, confirm=True), "pairing_required")
        result = self.result(self.mutate("bluetooth_connect", adapter="hci0", address=BT_TARGET["address"],
                                         pair=True, trust=True, confirm=True))
        self.assertEqual([call.args[1] for call in action.call_args_list], ["Pair", "Connect", "Trust"])
        self.assertTrue(result["device"]["trusted"])
        self.assertTrue(all(call.args == ("/org/bluez/hci0", BT_TARGET["address"]) for call in find.call_args_list))

    def test_known_bluetooth_devices_include_radio_and_cached_state_without_scanning(self):
        self.mock(bluetooth, "_paths", return_value=["/org/bluez/hci0", "/org/bluez/hci1"])
        self.mock(bluetooth, "_adapter", return_value="/org/bluez/hci1")
        self.mock(bluetooth, "_usb_adapter", side_effect=lambda radio:
                  {"usb_port": "1-14", "usb_id": "8087:0aaa"} if radio == "hci0" else {})
        self.mock(bluetooth, "_properties", return_value={"Address": "11:22:33:44:55:66",
                                                        "Alias": "Radio\x1b", "Powered": True, "Discovering": False})
        self.mock(bluetooth, "_devices", side_effect=lambda path: [(path + "/dev_AA_BB_CC_DD_EE_FF", {
            "address": BT_TARGET["address"], "name": "Cached controller", "paired": True,
            "connected": False, "trusted": False})])
        discovery = self.mock(bluetooth, "_discovery")
        found = self.result(self.read("bluetooth_devices", adapter="hci0"))
        self.assertEqual(found["default_adapter"], "hci1")
        self.assertEqual(len(found["adapters"]), 2)
        self.assertEqual(found["devices"][0]["target"], BT_TARGET)
        self.assertFalse(found["devices"][0]["connected"])
        self.assertEqual(found["adapters"][0]["name"], "Radio")
        self.assertEqual(found["adapters"][0]["usb_port"], "1-14")
        self.assertEqual(found["adapters"][0]["usb_id"], "8087:0aaa")
        self.assertNotIn("usb_port", found["adapters"][1])
        discovery.assert_not_called()

    def test_bluetooth_power_on_requires_reviewed_radio_and_readback(self):
        params = {"adapter": "hci0", "address": "AA:00:11:22:33:44", "confirm": True}
        before = {"Address": params["address"], "Powered": False}
        after = {**before, "Powered": True}
        props = self.mock(bluetooth, "_properties", return_value=before)
        write = self.mock(bluetooth, "_run")
        self.mock(bluetooth.time, "sleep")
        for extra, code in (({"confirm": False}, "confirmation_required"),
                            ({"adapter": "hci0/other"}, "invalid_request"),
                            ({"address": "00:11:22:33:44:55"}, "adapter_changed"),
                            ({"powered": False}, "invalid_request")):
            self.error(self.mutate("bluetooth_power_on", **{**params, **extra}), code)
        write.assert_not_called()
        self.error(self.mutate("bluetooth_power_on", **params), "action_failed")
        write.reset_mock()
        props.side_effect = [before, before, after, after]
        for _ in range(2):
            self.assertTrue(self.result(self.mutate("bluetooth_power_on", **params))["powered"])
        write.assert_called_once_with(*bluetooth.BUS, "--timeout=5s", "set-property", "org.bluez",
                                      "/org/bluez/hci0", bluetooth.ADAPTER, "Powered", "b", "true")

    def bluetooth_wake_device(self):
        path = "/org/bluez/hci0/dev_AA_BB_CC_DD_EE_FF"
        state = {"Alias": "N64 Controller", "Address": BT_TARGET["address"], "Icon": "input-gaming",
                 "Paired": True, "Connected": True, "Trusted": False, "WakeAllowed": False}

        def read(device_path, interface, *keys):
            self.assertEqual((device_path, interface), (path, bluetooth.DEVICE))
            try:
                return {key: state[key] for key in keys}
            except KeyError as exc:
                raise RuntimeError("Unsupported field") from exc

        self.mock(bluetooth, "_paths", return_value=[path])
        self.mock(bluetooth, "_properties", side_effect=read)
        return path, state, self.mock(bluetooth, "_run")

    def test_bluetooth_wake_updates_only_the_selected_controller_and_checks_readback(self):
        path, state, write = self.bluetooth_wake_device()
        write.side_effect = lambda *args: state.update(WakeAllowed=args[-1] == "true")
        for enabled in (True, False):
            params = {"target": BT_TARGET, "enabled": enabled, "confirm": True, "operation_id": str(uuid4())}
            result = self.result(self.mutate("bluetooth_wake", **params))
            self.assertEqual(result["target"], BT_TARGET)
            self.assertIs(result["wake_allowed"], enabled)
            self.assertTrue(result["verified"])
            self.assertEqual(self.result(self.mutate("bluetooth_wake", **params)), result)
            self.result(self.mutate("bluetooth_wake", target=BT_TARGET, enabled=enabled, confirm=True))
            write.assert_called_once_with(*bluetooth.BUS, "--timeout=5s", "set-property", "org.bluez",
                                          path, bluetooth.DEVICE, "WakeAllowed", "b", str(enabled).lower())
            write.reset_mock()
        self.assertFalse(state["Trusted"])
        self.usb_selected.assert_not_called()
        self.actions.assert_not_called()

    def test_bluetooth_wake_refuses_stale_unsupported_and_malformed_targets(self):
        _, state, write = self.bluetooth_wake_device()
        params = {"target": BT_TARGET, "enabled": True, "confirm": True}
        self.error(self.read("bluetooth_wake", **params), "operation_id_required")
        for extra, code in (({"confirm": False}, "confirmation_required"), ({"enabled": 1}, "invalid_request"),
                            ({"target": USB_TARGET}, "invalid_request"), ({"path": "/org/bluez"}, "invalid_request"),
                            ({"target": {**BT_TARGET, "adapter": "hci1"}}, "device_changed"),
                            ({"target": {**BT_TARGET, "address": "00:11:22:33:44:55"}}, "device_changed")):
            self.error(self.mutate("bluetooth_wake", **{**params, **extra}), code)
        for field, value in (("Paired", False), ("Connected", False), ("Icon", "input-keyboard")):
            with patch.dict(state, {field: value}):
                self.error(self.mutate("bluetooth_wake", **params), "device_changed")
        # The paired device can disconnect between discovery and the write.
        def disconnect(_path):
            state["Connected"] = False
            return False

        with patch.dict(state), patch.object(bluetooth, "_wake_allowed", side_effect=disconnect):
            self.error(self.mutate("bluetooth_wake", **params), "device_changed")
        del state["WakeAllowed"]
        self.error(self.mutate("bluetooth_wake", **params), "wake_unavailable")
        write.assert_not_called()

    def test_bluetooth_wake_cannot_claim_success_on_denial_stale_readback_or_disconnect(self):
        _, state, write = self.bluetooth_wake_device()
        params = {"target": BT_TARGET, "enabled": True, "confirm": True}
        write.side_effect = RuntimeError("Access denied")
        denied = self.mutate("bluetooth_wake", **params)
        self.error(denied, "action_failed")
        self.assertIn("Access denied", denied["error"]["message"])
        write.side_effect = None
        self.error(self.mutate("bluetooth_wake", **params), "action_failed")
        write.side_effect = lambda *_: state.update(Connected=False, WakeAllowed=True)
        self.error(self.mutate("bluetooth_wake", **params), "device_changed")

    def test_shortcut_keys_and_mutation_confirmations_preserve_existing_ownership_checks(self):
        inspect = self.mock(shortcut, "inspect", return_value={"state": "available", "key": shortcut.DEFAULT_KEY,
                                                               "message": "Available", "legacy": False})
        install = self.mock(shortcut, "install", side_effect=ValueError("Foreign assignment"))
        remove = self.mock(shortcut, "remove", return_value={"state": "available", "message": "Removed"})
        self.assertEqual(len(self.result(self.read("shortcut_inspect"))["keys"]), 26)
        self.error(self.mutate("shortcut_install", key="/bin/sh", confirm=True), "invalid_request")
        self.error(self.mutate("shortcut_install", confirm=True), "action_failed")
        self.error(self.mutate("shortcut_remove", confirm=False), "confirmation_required")
        self.result(self.mutate("shortcut_remove", confirm=True))
        install.assert_called_once_with(shortcut.DEFAULT_KEY)
        remove.assert_called_once_with()
        inspect.assert_called_once_with(shortcut.DEFAULT_KEY)

    def test_shortcut_prepare_requires_a_valid_key_confirmation_and_active_normal_user(self):
        prepare = self.mock(shortcut, "prepare")
        self.error(self.read("shortcut_prepare", confirm=True), "operation_id_required")
        self.error(self.mutate("shortcut_prepare", confirm=False), "confirmation_required")
        self.error(self.mutate("shortcut_prepare", confirm=True, key="/bin/sh"), "invalid_request")
        self.error(self.mutate("shortcut_prepare", confirm=True, steam_account="untrusted"), "invalid_request")
        self.session_problem.return_value = "This desktop is not active."
        self.error(self.mutate("shortcut_prepare", confirm=True), "session_unavailable")
        self.euid.return_value = 0
        self.error(self.mutate("shortcut_prepare", confirm=True), "wrong_user")
        prepare.assert_not_called()

    def test_community_layout_validates_the_preset_before_invalidating_any_input(self):
        prepare = self.mock(shortcut, "prepare", return_value={"steam_requested": True})
        invalidate = self.mock(web, "_invalidate_trial")
        for invalid in ({"community_layout": 1}, {"community_layout": None},
                        {"community_layout": "true"}, {"uri": "steam://open/settings"},
                        {"community_layout": True, "key": "Ctrl+Alt+Shift+T"}):
            self.error(self.mutate("shortcut_prepare", confirm=True, target=USB_TARGET, **invalid),
                       "invalid_request")
        invalidate.assert_not_called()
        prepare.assert_not_called()
        self.result(self.mutate("shortcut_prepare", confirm=True, target=USB_TARGET, community_layout=True))
        prepare.assert_called_once_with(shortcut.DEFAULT_KEY, community_layout=True)
        invalidate.assert_called_once()
        self.result(self.mutate("shortcut_prepare", confirm=True, community_layout=False))
        prepare.assert_called_with(shortcut.DEFAULT_KEY, community_layout=False)

    def test_shortcut_prepare_retains_partial_success_without_replaying_or_claiming_input(self):
        key = "Ctrl+Alt+Shift+T"
        partial = {"state": "installed", "key": key, "message": "Desktop ready; open Steam and save the mapping.",
                   "legacy": False, "steam_requested": False}
        complete = {**partial, "message": "Steam settings requested; save the mapping.", "steam_requested": True}
        prepare = self.mock(shortcut, "prepare", side_effect=[partial, complete])
        self.result(self.mutate("verification_record", target=USB_TARGET,
                               answers=dict.fromkeys(verification.CHECKS, "yes")))
        operation_id = str(uuid4())
        first = self.mutate("shortcut_prepare", confirm=True, key=key, target=USB_TARGET,
                            operation_id=operation_id)
        self.assertEqual(self.result(first), partial)
        replay = self.mutate("shortcut_prepare", confirm=True, key=key, target=USB_TARGET,
                             operation_id=operation_id)
        self.assertEqual(replay, first)
        prepare.assert_called_once_with(key, community_layout=False)
        latest = self.result(self.read("verification_history", target=USB_TARGET))["latest"]
        self.assertEqual(latest["input"]["answer"], "skip")
        self.assertTrue(all(latest[check]["answer"] == "yes" for check in verification.CHECKS if check != "input"))
        self.assertEqual(controller_profiles.load(), [])
        retried = self.result(self.mutate("shortcut_prepare", confirm=True, key=key, target=USB_TARGET))
        self.assertEqual(retried, complete)
        self.assertEqual(prepare.call_count, 2)

    def test_shortcut_prepare_rejects_a_missing_selected_controller_before_preparation(self):
        prepare = self.mock(shortcut, "prepare")
        self.usb_selected.side_effect = ValueError("Selected receiver disconnected")
        self.error(self.mutate("shortcut_prepare", confirm=True, target=USB_TARGET), "device_changed")
        prepare.assert_not_called()

    def test_trials_invalidate_only_affected_answers_before_side_effect(self):
        self.result(self.mutate("verification_record", target=USB_TARGET, answers=dict.fromkeys(verification.CHECKS, "yes")))

        def suspend(*_args, **_kwargs):
            latest = verification.latest(web._resolve_target(USB_TARGET))
            self.assertEqual(latest["wake"]["answer"], "skip")
            self.assertEqual(latest["picture"]["answer"], "skip")
            self.assertEqual(latest["audio"]["answer"], "skip")
            self.assertEqual(latest["input"]["answer"], "yes")
            self.assertEqual(latest["trigger"]["answer"], "yes")
            raise RuntimeError("Suspend failed")

        self.run.side_effect = suspend
        self.error(self.mutate("suspend", confirm=True, target=USB_TARGET), "action_failed")
        latest = self.result(self.read("verification_history", target=USB_TARGET))["latest"]
        self.assertEqual(latest["wake"]["answer"], "skip")
        self.assertEqual(len(verification.history(web._resolve_target(USB_TARGET))), 8)

    def test_trial_does_not_start_when_history_cannot_invalidate_or_target_disappeared(self):
        self.mock(verification, "record_many", side_effect=OSError("History read only"))
        self.error(self.mutate("steam_launch", target=USB_TARGET), "action_failed")
        self.device["id"] = "2dc8:ffff"
        self.error(self.mutate("suspend", target=USB_TARGET, confirm=True), "device_changed")
        self.play.assert_not_called()
        self.run.assert_not_called()

    def dock_pro3(self, model="pro-3"):
        target = {"kind": "usb", "port": "1-8", "id": "2dc8:310b"}
        self.device.update(target, kind="controller", name="8BitDo Pro 3 Receiver")
        profile = self.result(self.mutate("profile_save", revision=controller_profiles.snapshot()[1],
                                          changes={"model_id": model, "binding": target}))["profile"]
        self.result(self.mutate("verification_record", target=target, answers=dict.fromkeys(verification.CHECKS, "yes")))
        self.device.update(kind="receiver", id="2dc8:3109", gamepads=[], drivers=["usbhid"])
        return {"target": target, "idle_pro3_profile": profile["id"]}

    def idle_adapter(self, connection="adapter2"):
        target = {"kind": "usb", "port": "1-8", "id": "2dc8:3106"}
        self.device.update(target, kind="controller", name="8BitDo Receiver")
        changes = {"binding": target, "connection_type": connection}
        profile = self.result(self.mutate("profile_save", revision=controller_profiles.snapshot()[1],
                                          changes=changes))["profile"]
        self.device.update(kind="receiver", id="2dc8:3107", name="IDLE", gamepads=[])
        return {"target": target, "idle_adapter_profile": profile["id"]}

    def test_idle_adapter_sleep_requires_review_and_preserves_the_active_binding(self):
        trial = self.idle_adapter()
        before = controller_profiles.snapshot()
        record = self.mock(verification, "record_many")
        self.error(self.mutate("suspend", **trial, confirm=False), "confirmation_required")
        self.error(self.mutate("suspend", **trial, confirm=True, idle_pro3_profile=str(uuid4())), "invalid_request")
        self.error(self.mutate("suspend", target=trial["target"], confirm=True), "device_changed")
        self.error(self.mutate("steam_launch", **trial), "invalid_request")
        self.error(self.mutate("steam_launch", target=trial["target"]), "device_changed")
        self.error(self.mutate("suspend", target=trial["target"], confirm=True,
                               idle_adapter_profile=str(uuid4())), "device_changed")
        for changes in ({"port": "1-9"}, {"id": "2dc8:3109"}, {"name": "8BitDo Receiver"},
                        {"kind": "controller"}, {"gamepads": ["event9"]}):
            with self.subTest(changes=changes), patch.dict(self.device, changes):
                self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        self.run.assert_not_called()
        record.assert_not_called()
        self.result(self.mutate("suspend", **trial, confirm=True))
        self.assertEqual(record.call_args.args[0]["id"], "2dc8:3106")
        self.assertEqual(record.call_args.args[1], dict.fromkeys(("wake", "picture", "audio"), "skip"))
        self.run.assert_called_once_with(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)
        self.assertEqual(controller_profiles.snapshot(), before)

    def test_idle_adapter_rejects_unrelated_3106_and_rechecks_after_recording(self):
        trial = self.idle_adapter("receiver")
        record = self.mock(verification, "record_many", side_effect=lambda *_: self.device.update(id="2dc8:3106"))
        self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        record.assert_not_called()
        self.result(self.mutate("profile_save", id=trial["idle_adapter_profile"],
                                revision=controller_profiles.snapshot()[1], changes={"connection_type": "adapter"}))
        self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        record.assert_called_once()
        self.run.assert_not_called()

    def test_confirmed_idle_pro3_sleep_preserves_the_active_binding_and_history(self):
        trial = self.dock_pro3()
        before = controller_profiles.snapshot()
        idle = web._resolve_target(dict(trial["target"], id="2dc8:3109"))
        operation_id = str(uuid4())
        reply = self.mutate("suspend", **trial, confirm=True, operation_id=operation_id)
        self.result(reply)
        self.assertEqual(self.mutate("suspend", **trial, confirm=True, operation_id=operation_id), reply)
        self.run.assert_called_once_with(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)
        self.assertEqual(controller_profiles.snapshot(), before)
        self.assertEqual(verification.history(idle), [])
        self.device.update(kind="controller", id="2dc8:310b", gamepads=["event26"], drivers=["xpad"])
        history = self.result(self.read("verification_history", target=trial["target"]))
        self.assertEqual(len(history["history"]), 8)
        self.assertEqual({key: item["answer"] for key, item in history["latest"].items()},
                         {"input": "yes", "trigger": "yes", "wake": "skip", "picture": "skip", "audio": "skip"})
        self.result(self.mutate("verification_record", target=trial["target"], answers={"wake": "yes"}))
        self.assertEqual(len(verification.history(web._resolve_target(trial["target"]))), 9)

    def test_idle_pro3_requires_confirmation_and_does_not_relax_other_target_checks(self):
        trial = self.dock_pro3()
        target = trial["target"]
        record = self.mock(verification, "record_many")
        self.error(self.mutate("suspend", **trial, confirm=False), "confirmation_required")
        self.error(self.mutate("suspend", confirm=True, target=target), "device_changed")
        self.error(self.mutate("suspend", confirm=True, idle_pro3_profile=trial["idle_pro3_profile"]), "invalid_request")
        self.error(self.mutate("steam_launch", **trial), "invalid_request")
        self.error(self.mutate("steam_launch", target=target), "device_changed")
        self.error(self.mutate("verification_record", target=target, answers={"wake": "yes"}), "device_changed")
        self.error(self.read("verification_history", target=target), "device_changed")
        self.error(self.read("wake_preview", target=target, state="enabled", parents=False, persistent=True),
                   "device_changed")
        self.session_problem.return_value = "Sign in locally."
        self.error(self.mutate("suspend", **trial, confirm=True), "session_unavailable")
        record.assert_not_called()
        self.play.assert_not_called()
        self.run.assert_not_called()

    def test_idle_pro3_rejects_other_receivers_ports_and_active_input(self):
        trial = self.dock_pro3()
        record = self.mock(verification, "record_many")
        for changes in ({"port": "1-9"}, {"id": "2dc8:2031"}, {"id": "2dc8:310b"},
                        {"name": "8BitDo Pro 3 Receiver copy"}, {"kind": "controller"}, {"gamepads": ["event8"]}):
            with self.subTest(changes=changes), patch.dict(self.device, changes):
                self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        for invalid in (BT_TARGET, USB_TARGET, dict(trial["target"], id="2dc8:3109")):
            self.error(self.mutate("suspend", confirm=True, target=invalid,
                                   idle_pro3_profile=trial["idle_pro3_profile"]), "invalid_request")
        record.assert_not_called()
        self.run.assert_not_called()

    def test_idle_pro3_requires_the_exact_saved_profile_and_no_competing_label(self):
        trial = self.dock_pro3()
        record = self.mock(verification, "record_many")
        self.error(self.mutate("suspend", confirm=True, target=trial["target"],
                               idle_pro3_profile=str(uuid4())), "device_changed")
        self.device["port"] = "1-9"
        self.error(self.mutate("suspend", confirm=True, target=dict(trial["target"], port="1-9"),
                               idle_pro3_profile=trial["idle_pro3_profile"]), "device_changed")
        self.device["port"] = trial["target"]["port"]
        self.result(self.mutate("profile_save", revision=controller_profiles.snapshot()[1],
                                changes={"binding": dict(trial["target"], id="2dc8:3109")}))
        self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        record.assert_not_called()
        self.run.assert_not_called()

    def test_idle_pro3_rejects_another_model_using_the_same_id(self):
        trial = self.dock_pro3(model="pro-2")
        record = self.mock(verification, "record_many")
        self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        record.assert_not_called()
        self.run.assert_not_called()

    def test_idle_pro3_rechecks_after_invalidation_and_never_sleeps_on_a_failed_write(self):
        trial = self.dock_pro3()
        record = self.mock(verification, "record_many", side_effect=OSError("Read only"))
        self.error(self.mutate("suspend", **trial, confirm=True), "action_failed")
        record.side_effect = lambda *_: self.device.update(id="2dc8:310b", kind="controller", gamepads=["event8"])
        self.error(self.mutate("suspend", **trial, confirm=True), "device_changed")
        self.run.assert_not_called()

    def test_refresh_confirmation_is_checked_before_invalidating_observations(self):
        record = self.mock(verification, "record_many")
        self.error(self.mutate("refresh_display", target=USB_TARGET, confirm=False), "confirmation_required")
        record.assert_not_called()
        self.refresh.assert_not_called()
        self.result(self.mutate("refresh_display", target=USB_TARGET, confirm=True))
        self.assertEqual(record.call_args.args[1], {"trigger": "skip", "picture": "skip", "audio": "skip"})
        self.refresh.assert_called_once_with(apply=True)

    def test_steam_controller_handoff_never_writes_layout_or_automatic_player_observation(self):
        handoff = self.mock(shortcut, "open_steam", return_value="Open Controller settings")
        self.result(self.mutate("steam_controller_settings"))
        handoff.assert_called_once_with()
        self.assertEqual(controller_profiles.load(), [])
        self.play.assert_not_called()

    def test_resume_trial_uses_revision_checked_captured_settings(self):
        resume = self.mock(session, "resume")
        original = self.result(self.read("settings_get"))
        self.result(self.mutate("resume_test", revision=original["revision"], confirm=True))
        resume.assert_called_once_with(settings=original["settings"])
        self.result(self.mutate("settings_save", revision=original["revision"], changes={"RESUME_DELAY": "11"}))
        self.error(self.mutate("resume_test", revision=original["revision"], confirm=True), "settings_conflict")
        self.assertEqual(resume.call_count, 1)

    def test_support_export_is_allowlisted_json_and_never_accepts_a_path(self):
        report = self.mock(verification, "support_report", return_value={"schema": 1, "observations": []})
        result = self.result(self.read("support_report", target=USB_TARGET))
        self.assertEqual(result["report"]["schema"], 1)
        self.assertEqual(report.call_args.args[0]["key"], USB_TARGET["port"])
        self.error(self.read("support_report", target=USB_TARGET, path="/tmp/report.json"), "invalid_request")
        self.assertFalse((self.root / "report.json").exists())

    def test_wake_research_is_target_free_and_never_collects_or_changes_hardware(self):
        diagnostics = self.mock(doctor, "report")
        board = self.mock(web.power_on, "report")
        report = self.result(self.read("wake_research"))
        self.assertIn("prompt", report)
        self.assertIsInstance(report["report"], dict)
        self.assertIn("docs/wake-on-lan.md", report["documentation_url"])
        self.assertIn("system-capability-reports", report["contribution_url"])
        self.usb_selected.assert_not_called()
        self.usb_discover.assert_not_called()
        self.bt_connected.assert_not_called()
        diagnostics.assert_not_called()
        board.assert_not_called()
        self.run.assert_not_called()
        self.actions.assert_not_called()
        self.assertFalse(config.CONFIG.exists())
        for parameters in ({"target": USB_TARGET}, {"path": "/tmp/report.json"},
                           {"mac": "AA:BB:CC:DD:EE:FF"}, {"operation_id": str(uuid4())}):
            with self.subTest(parameters=tuple(parameters)):
                self.error(self.read("wake_research", **parameters), "invalid_request")

    def test_desktop_actions_require_active_local_graphical_session_but_labels_do_not(self):
        problem = "This desktop is not in the foreground, which can be normal during Remote Desktop."
        self.session_problem.side_effect = lambda *, require_active=True: problem if require_active else None
        for action, params in (("steam_launch", {}), ("suspend", {"confirm": True}),
                               ("bluetooth_wake", {"target": BT_TARGET, "enabled": True, "confirm": True}),
                               ("bluetooth_scan", {"seconds": 1}), ("shortcut_remove", {"confirm": True})):
            response = self.mutate(action, **params)
            self.error(response, "session_unavailable")
            self.assertEqual(response["error"]["message"], problem)
        revision = self.result(self.read("profiles"))["revision"]
        self.result(self.mutate("profile_save", revision=revision, changes={"nickname": "Offline label"}))
        self.play.assert_not_called()
        self.run.assert_not_called()

    def test_corrupt_settings_do_not_hide_profile_reads_or_listener_recovery(self):
        config.CONFIG.parent.mkdir(parents=True)
        config.CONFIG.write_text("RESUME_DELAY=broken\n")
        self.error(self.read("settings_get"), "action_failed")
        self.result(self.read("profiles"))
        self.result(self.mutate("listener", enabled=False))
        self.actions.assert_called_once_with("disable")
        self.assertEqual(config.CONFIG.read_text(), "RESUME_DELAY=broken\n")

    def test_main_writes_one_json_document_and_redirects_backend_progress(self):
        self.play.side_effect = lambda: print("Steam requested")
        outgoing, diagnostic = io.StringIO(), io.StringIO()
        payload = request("steam_launch", operation_id=str(uuid4()))
        with patch.object(sys, "stdin", io.StringIO(json.dumps(payload))), redirect_stdout(outgoing), redirect_stderr(diagnostic):
            code = web.main()
        self.assertEqual(code, 0)
        self.assertEqual(len(outgoing.getvalue().splitlines()), 1)
        self.assertTrue(json.loads(outgoing.getvalue())["ok"])
        self.assertIn("Steam requested", diagnostic.getvalue())

    def test_main_rejects_duplicate_fields_multiple_documents_and_nonfinite_numbers(self):
        samples = [
            '{"api_version":1,"action":"profiles","action":"suspend","parameters":{}}',
            '{"api_version":1,"action":"profiles","parameters":{"x":NaN}}',
            json.dumps(request("profiles")) + "\n" + json.dumps(request("profiles")),
            "[" * (web.MAX_REQUEST + 1),
        ]
        for payload in samples:
            with self.subTest(payload=payload[:80]):
                outgoing = io.StringIO()
                with patch.object(sys, "stdin", io.StringIO(payload)), redirect_stdout(outgoing):
                    self.assertEqual(web.main(), 1)
                self.error(json.loads(outgoing.getvalue()), "invalid_request")
        self.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
