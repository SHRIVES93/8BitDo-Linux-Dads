"""History preserves explicit observations and invalidates only relevant context."""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src.button_buddy import config, reconnect, session, verification


class VerificationTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(config, "CONFIG", self.root / "config"))
        stack.enter_context(patch.object(reconnect, "DIRECTORY", self.root / "units"))
        self.settings = config._read(config.EXAMPLE)
        stack.enter_context(patch.object(config, "load", side_effect=lambda: self.settings.copy()))
        self.wake_context = {"complete": True, "state": "enabled", "saved_state": "enabled", "persistent": True}
        self.service_context = {
            reconnect.UNIT: {"complete": True, "load": "loaded", "active": "active", "enabled": "enabled"},
            session.UNIT: {"complete": True, "load": "loaded", "active": "active", "enabled": "enabled"}}
        self.read_usb = verification._usb_context
        self.read_service = verification._service_context
        self.usb_probe = stack.enter_context(patch.object(verification, "_usb_context", side_effect=lambda _: self.wake_context.copy()))
        self.service_probe = stack.enter_context(patch.object(verification, "_service_context", side_effect=lambda name: self.service_context[name].copy()))
        self.target = {"key": "1-2", "id": "2dc8:2031", "kind": "receiver", "port": "1-2", "name": "Private name"}

    def test_explicit_results_survive_reload_and_keep_failed_history(self):
        first = verification.record(self.target, "wake", "no")
        verification.record(self.target, "wake", "yes")
        self.assertEqual([item["answer"] for item in verification.history(self.target)], ["no", "yes"])
        self.assertEqual(verification.latest(self.target)["wake"]["answer"], "yes")
        self.assertFalse(verification.latest(self.target)["wake"]["stale"])
        self.assertIn("+00:00", first["date"])
        self.assertEqual(verification._path().stat().st_mode & 0o777, 0o600)
        self.assertNotIn("Private name", verification._path().read_text())

    def test_identical_devices_and_cosmetic_changes_do_not_share_or_invalidate_answers(self):
        verification.record(self.target, "input", "yes")
        other = {**self.target, "key": "1-3", "port": "1-3"}
        self.assertEqual(verification.history(other), [])
        renamed = {**self.target, "name": "Blue", "color": "cyan"}
        self.assertFalse(verification.latest(renamed)["input"]["stale"])

    def test_relevant_setting_change_marks_only_affected_checks_stale(self):
        verification.record(self.target, "input", "yes")
        verification.record(self.target, "wake", "yes")
        self.settings["START_STEAM"] = "1" if self.settings["START_STEAM"] == "0" else "0"
        result = verification.latest(self.target)
        self.assertTrue(result["input"]["stale"])
        self.assertFalse(result["wake"]["stale"])
        self.assertEqual(len(verification.history(self.target)), 2)

    def test_new_trial_untested_answer_does_not_resurrect_old_success(self):
        verification.record(self.target, "picture", "yes")
        verification.record(self.target, "picture", "skip")
        self.assertEqual(verification.latest(self.target)["picture"]["answer"], "skip")

    def test_future_and_malformed_history_are_preserved(self):
        for raw in ('{"schema":2,"observations":[]}', '{broken'):
            verification._path().write_text(raw)
            with self.assertRaises(ValueError):
                verification.record(self.target, "input", "yes")
            self.assertEqual(verification._path().read_text(), raw)

    def test_support_export_excludes_other_devices_and_local_identity(self):
        from src.button_buddy import doctor
        verification.record(self.target, "wake", "no")
        second = {**self.target, "key": "1-3", "port": "1-3"}
        verification.record(second, "wake", "yes")
        with patch.object(doctor, "report", return_value={"usb": [
                {"id": "2dc8:2031", "port": "1-2"}, {"id": "2dc8:2031", "port": "1-3"}]}):
            report = verification.support_report(self.target)
        self.assertEqual(report["diagnostics"]["usb"], [{"id": "2dc8:2031", "port": "1-2"}])
        self.assertEqual(len(report["observations"]), 1)
        self.assertNotIn("device", report["observations"][0])
        self.assertNotIn("Private name", json.dumps(report))

    def test_wake_live_and_saved_policy_changes_require_retesting(self):
        verification.record(self.target, "wake", "yes")
        verification.record(self.target, "input", "yes")
        for key, value in (("state", "disabled"), ("saved_state", "disabled"), ("persistent", False)):
            with self.subTest(key=key):
                previous = self.wake_context[key]
                self.wake_context[key] = value
                latest = verification.latest(self.target)
                self.assertTrue(latest["wake"]["stale"])
                self.assertFalse(latest["input"]["stale"])
                self.wake_context[key] = previous
        self.assertEqual(len(verification.history(self.target)), 2)

    def test_bluetooth_permission_changes_only_invalidate_wake_related_observations(self):
        target = {**self.target, "key": "bluetooth:hci0:AA:BB:CC:DD:EE:FF", "adapter": "hci0",
                  "kind": "bluetooth-controller", "wake_allowed": True}
        verification.record_many(target, dict.fromkeys(verification.CHECKS, "yes"))
        self.assertFalse(verification.latest(target)["wake"]["stale"])
        for allowed in (False, None):
            latest = verification.latest({**target, "wake_allowed": allowed})
            self.assertEqual({key for key, item in latest.items() if item["stale"]}, {"wake", "picture", "audio"})
        self.assertNotIn("AA:BB:CC:DD:EE:FF", verification._path().read_text())

    def test_watcher_and_listener_live_states_only_invalidate_relevant_checks(self):
        verification.record_many(self.target, {check: "yes" for check in verification.CHECKS})
        for unit, field, value, affected in (
                (reconnect.UNIT, "active", "inactive", {"trigger", "picture", "audio"}),
                (reconnect.UNIT, "enabled", "disabled", {"trigger", "picture", "audio"}),
                (session.UNIT, "active", "inactive", {"picture", "audio"}),
                (session.UNIT, "enabled", "disabled", {"picture", "audio"})):
            with self.subTest(unit=unit, field=field):
                previous = self.service_context[unit][field]
                self.service_context[unit][field] = value
                latest = verification.latest(self.target)
                self.assertEqual({key for key, item in latest.items() if item["stale"]}, affected)
                self.service_context[unit][field] = previous

    def test_repeated_unknown_context_never_makes_an_old_pass_fresh(self):
        self.wake_context = {"complete": False, "state": "unavailable"}
        self.service_context[reconnect.UNIT]["complete"] = False
        verification.record_many(self.target, {"wake": "yes", "trigger": "yes", "input": "yes"})
        latest = verification.latest(self.target)
        self.assertTrue(latest["wake"]["stale"])
        self.assertTrue(latest["trigger"]["stale"])
        self.assertFalse(latest["input"]["stale"])
        self.assertEqual([item["answer"] for item in verification.history(self.target)], ["yes"] * 3)

    def test_a_trial_uses_one_probe_and_one_atomic_history_update(self):
        verification.record_many(self.target, {"wake": "skip", "picture": "skip", "audio": "skip"})
        self.assertEqual(self.usb_probe.call_count, 1)
        self.assertEqual(self.service_probe.call_count, 2)
        self.usb_probe.reset_mock()
        self.service_probe.reset_mock()
        verification.latest(self.target)
        self.assertEqual(self.usb_probe.call_count, 1)
        self.assertEqual(self.service_probe.call_count, 2)

    def test_selected_sysfs_probe_checks_id_and_actual_path_without_enumerating_devices(self):
        from src.button_buddy import usb, wake
        host = self.root / "sys/devices/pci0000:00/0000:00:14.0"
        root_hub = host / "usb1"
        hub = root_hub / "1-2"
        selected = hub / "1-2.3"
        for path, identity, kind in ((root_hub, "1d6b:0002", "09"), (hub, "1234:5678", "09"),
                                     (selected, "2dc8:2031", "00")):
            (path / "power").mkdir(parents=True, exist_ok=True)
            (path / "idVendor").write_text(identity[:4])
            (path / "idProduct").write_text(identity[5:])
            (path / "bDeviceClass").write_text(kind)
            (path / "power/wakeup").write_text("enabled")
        (host / "power").mkdir()
        (host / "power/wakeup").write_text("enabled")
        bus = self.root / "sys/bus/usb/devices"
        bus.mkdir(parents=True)
        (bus / "1-2.3").symlink_to(selected, target_is_directory=True)
        target = {**self.target, "port": "1-2.3", "key": "1-2.3"}
        with patch.object(usb, "USB", bus), patch.object(usb, "discover", side_effect=AssertionError("No broad scan")), \
                patch.object(wake, "status", return_value={"managed": True, "managed_identity": target["id"],
                             "saved_state": "enabled", "persistent": True, "include_parents": True, "reason": ""}):
            original = self.read_usb(target)
            self.assertTrue(original["complete"])
            (selected / "power/wakeup").write_text("disabled")
            self.assertEqual(self.read_usb(target)["state"], "disabled")
            (hub / "power/wakeup").write_text("disabled")
            self.assertNotEqual(self.read_usb(target)["path"], original["path"])
            (selected / "idProduct").write_text("6009")
            self.assertFalse(self.read_usb(target)["complete"])
            self.assertFalse(self.read_usb({**target, "port": "../../outside"})["complete"])
            (selected / "idProduct").write_text("2031")
            def swapped(_device):
                (selected / "idProduct").write_text("6009")
                return {}
            with patch.object(wake, "status", side_effect=swapped):
                self.assertFalse(self.read_usb(target)["complete"])

    def test_direct_pro3_observations_follow_only_the_verified_shared_root(self):
        from src.button_buddy import usb, wake
        target = {**self.target, "id": "2dc8:310b"}
        host = self.root / "sys/devices/pci0000:00/0000:00:14.0"
        hub = host / "usb1"
        receiver = hub / target["port"]
        bus = self.root / "bus"
        bus.mkdir()
        for path in (host, hub, receiver):
            (path / "power").mkdir(parents=True)
            if path != receiver:
                (path / "power/wakeup").write_text("enabled")
            if path != host:
                (bus / path.name).symlink_to(path)
        for path, attrs in (
                (host, {"vendor": "0x8086", "device": "0xa36d", "class": "0x0c0330"}),
                (hub, {"idVendor": "1d6b", "idProduct": "0002", "bDeviceClass": "09"}),
                (receiver, {"idVendor": "2dc8", "idProduct": "310b", "product": "8BitDo Pro 3 Receiver"})):
            for name, value in attrs.items():
                (path / name).write_text(value)
        self.usb_probe.side_effect = self.read_usb
        with patch.object(usb, "USB", bus), patch.object(wake.helper, "USB", bus), \
                patch.object(wake.helper, "RULES", self.root), patch.object(wake.helper, "RUNTIME", self.root), \
                patch.object(wake.helper, "_shared_original", return_value="disabled") as saved, \
                patch.object(wake.helper, "shared_hubs", side_effect=AssertionError("No broad scan")):
            answers = {"wake": "skip", "picture": "yes", "audio": "no", "input": "yes"}
            verification.record_many(target, answers)
            observed = verification.latest(target)
            self.assertEqual({k: item["answer"] for k, item in observed.items()}, answers)
            self.assertFalse(any(item["stale"] for item in observed.values()))
            public = verification._public_observation(observed["wake"])["context"]["usb_wake"]
            self.assertEqual(public["state"], "unavailable")
            self.assertEqual(public["shared_hub"], {"state": "enabled", "managed": True, "persistent": True})
            self.assertNotIn(host.name, verification._path().read_text())
            for path, changed in ((hub / "power/wakeup", "disabled"), (host / "device", "0x1234"),
                                  (receiver / "product", "Other receiver")):
                with self.subTest(path=path):
                    before = path.read_text()
                    path.write_text(changed)
                    latest = verification.latest(target)
                    self.assertEqual({k for k, v in latest.items() if v["stale"]}, {"wake", "picture", "audio"})
                    path.write_text(before)
            with patch.object(wake, "status", return_value={"reason": "Unsafe policy"}):
                self.assertFalse(self.read_usb(target)["complete"])
            saved.return_value = None
            self.assertTrue(verification.latest(target)["wake"]["stale"])
            self.assertFalse(self.read_usb(target)["complete"])

    def test_manager_failure_is_unknown_and_only_bounded_public_properties_are_kept(self):
        from src.button_buddy import systemd
        with patch.object(systemd, "unit_state", return_value=None) as state:
            self.assertFalse(self.read_service(reconnect.UNIT)["complete"])
            state.assert_called_once_with(reconnect.UNIT, user=True,
                                          properties=("LoadState", "ActiveState", "UnitFileState"))
        with patch.object(systemd, "unit_state", return_value={"LoadState": "loaded", "ActiveState": "active",
                          "UnitFileState": "disabled", "FragmentPath": "/private/home/personal.service"}):
            observed = self.read_service(reconnect.UNIT)
        self.assertTrue(observed["complete"])
        self.assertEqual(observed["enabled"], "disabled")
        self.assertNotIn("private", json.dumps(observed))

    def test_export_uses_a_value_checked_allowlist_for_edited_and_future_metadata(self):
        from src.button_buddy import doctor
        verification.record(self.target, "picture", "yes")
        private = "private-home-device-serial"
        data = json.loads(verification._path().read_text())
        item = data["observations"][0]
        item.update(id=private, date=private, fingerprint=private, future_note=private)
        item["context"].update(version=private, source_commit=private, kernel=private, desktop=private,
                               session=private, kernel_fingerprint=private, watcher=private,
                               future_metadata={"address": private}, complete=private,
                               settings={"KSCREEN_OUTPUT": private, "KSCREEN_TEMP_MODE": "1920x1080@60",
                                         "REFRESH_DISPLAY_MODE": private, "FUTURE_SETTING": private},
                               services={"watcher": {"load": "loaded", "active": private, "enabled": "disabled",
                                                      "complete": private, "future": private}, "extra": private},
                               usb_wake={"state": private, "saved_state": private, "complete": private,
                                         "managed": True, "path": private, "future": private})
        original = json.dumps(data)
        verification._path().write_text(original)
        diagnostics = {"version": private, "distribution": private, "desktop": private, "session": private,
                       "native_steam": private, "guidance": [private], "future_raw_log": private,
                       "usb": [{"id": self.target["id"], "port": self.target["port"], "name": private,
                                "serial": private, "gamepad": private, "xpad": True, "wake": private},
                               {"id": "2dc8:6009", "port": "1-3", "name": private}],
                       "power_on": {"identity": {"product_name": private}, "profile": private,
                                    "status": "unknown", "sources": [{"url": private}], "future": private}}
        with patch.object(doctor, "report", return_value=diagnostics):
            report = verification.support_report(self.target)
        self.assertNotIn(private, json.dumps(report))
        public = report["observations"][0]
        self.assertEqual(set(public), {"check", "answer", "context"})
        self.assertEqual(public["context"]["settings"], {"KSCREEN_TEMP_MODE": "1920x1080@60"})
        self.assertEqual(public["context"]["services"], {"watcher": {"load": "loaded", "enabled": "disabled"}})
        self.assertEqual(report["diagnostics"]["usb"], [{"id": self.target["id"], "port": self.target["port"], "xpad": True}])
        self.assertEqual(report["diagnostics"]["power_on"], {"status": "unknown"})
        self.assertEqual(verification._path().read_text(), original)

    def test_export_keeps_public_context_and_writes_a_private_new_file(self):
        from src.button_buddy import doctor, power_on_catalog
        verification.record(self.target, "wake", "no")
        destination = self.root / "selected-support.json"
        diagnostic = {"version": "0.30.1", "distribution": "debian 13", "desktop": "Plasma", "session": "wayland",
                      "native_steam": True, "flatpak_steam": None, "watcher": "active", "listener": "inactive",
                      "usb": [{"id": self.target["id"], "port": self.target["port"], "gamepad": True,
                               "xpad": True, "wake": "enabled"}],
                      "power_on": {"status": "documented", "profile": power_on_catalog.CATALOG[0].key,
                                   "firmware_settings": "not_checked", "receiver": "unverified"}}
        with patch.object(doctor, "report", return_value=diagnostic):
            report = verification.write_report(self.target, destination)
            with self.assertRaises(FileExistsError):
                verification.write_report(self.target, destination)
        self.assertEqual(report["diagnostics"]["distribution"], "debian 13")
        self.assertEqual(report["diagnostics"]["power_on"]["profile"], power_on_catalog.CATALOG[0].key)
        item = report["observations"][0]
        self.assertEqual(item["answer"], "no")
        self.assertIn("+00:00", item["date"])
        self.assertEqual(item["context"]["usb_wake"]["state"], "enabled")
        self.assertNotIn("fingerprint", item)
        self.assertNotIn("kernel_fingerprint", item["context"])
        self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(destination.read_text()), report)
