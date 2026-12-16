"""Synthetic USB topology and privileged-transaction tests; no hardware writes."""
from argparse import Namespace
from contextlib import ExitStack, redirect_stdout
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import stat
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.button_buddy import usb, wake, wake_helper as helper


class Topology(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(TemporaryDirectory()))
        self.bus = self.root / "bus"
        self.inputs = self.root / "inputs"
        self.tree = self.root / "devices" / "host" / "usb1"
        self.rules = self.root / "rules"
        self.runtime = self.root / "run"
        for path in (self.bus, self.inputs, self.tree, self.rules, self.runtime):
            path.mkdir(parents=True)
        for module in (usb, helper):
            self.stack.enter_context(patch.object(module, "USB", self.bus))
        self.stack.enter_context(patch.object(usb, "INPUT", self.inputs))
        self.stack.enter_context(patch.object(helper, "RULES", self.rules))
        self.stack.enter_context(patch.object(helper, "RUNTIME", self.runtime))
        self.stack.enter_context(patch.object(helper.os, "geteuid", return_value=0))
        original_fstat = os.fstat

        def root_owned(fd):
            values = list(original_fstat(fd))
            values[4] = 0  # The fixture models root-owned sysfs/udev records.
            return os.stat_result(values)

        self.stack.enter_context(patch.object(helper.os, "fstat", side_effect=root_owned))
        self.reload = self.stack.enter_context(patch.object(helper, "_reload"))
        self.hub = self.device("1-11", "05e3:0608", kind="09")
        self.pad = self.device("1-11.2", "2dc8:2031", parent=self.hub)

    def device(self, port, identity, parent=None, kind="00", wake_state="disabled"):
        path = (parent or self.tree) / port
        path.mkdir()
        (path / "idVendor").write_text(identity[:4])
        (path / "idProduct").write_text(identity[5:])
        (path / "bDeviceClass").write_text(kind)
        (path / "product").write_text("Synthetic " + port)
        (path / "power").mkdir()
        (path / "power/wakeup").write_text(wake_state + "\n")
        (self.bus / port).symlink_to(path)
        return path

    def gamepad(self, path, number=0):
        node = path / (path.name + ":1.0") / "input" / f"input{number}"
        (node / "capabilities").mkdir(parents=True)
        index, offset = divmod(0x130, 8 * __import__("struct").calcsize("P"))
        (node / "capabilities/key").write_text(" ".join([f"{1 << offset:x}", *(["0"] * index)]))
        event = self.inputs / f"event{number}"
        event.mkdir()
        (event / "device").symlink_to(node)
        return node

    def request(self, port="1-11.2", identity="2dc8:2031", state="enabled", parents=True,
                persistent=True, action="set"):
        return {"protocol": 1, "action": action, "port": port, "identity": identity,
                "state": state, "persistent": persistent, "parents": parents, "replace": True,
                "topology": [["1-11", "05e3:0608"]] if port.startswith("1-11.") else []}

    def saved(self, port="1-11.2"):
        paths = helper.paths(port)
        return next(helper.read_record(port, path) for path in paths if path.exists())


class DiscoveryTests(Topology):
    def test_gamepad_belongs_to_receiver_not_its_parent_hub(self):
        generic = self.device("1-11.3", "045e:028e", parent=self.hub)
        self.gamepad(generic)
        records = {item["port"]: item for item in usb.discover()}
        self.assertEqual(set(records), {"1-11.2", "1-11.3"})
        self.assertEqual(records["1-11.2"]["kind"], "receiver")
        self.assertEqual(records["1-11.3"]["kind"], "controller")
        all_records = {item["port"]: item for item in usb.discover(all_devices=True)}
        self.assertEqual(all_records["1-11"]["gamepads"], [])
        self.assertEqual(all_records["1-11"]["kind"], "hub")

    def test_usb_bluetooth_radio_without_a_connected_controller_is_visible(self):
        adapter = self.device("1-3", "8087:0033")
        interface = adapter / "1-3:1.0"
        interface.mkdir()
        for name, value in (("Class", "e0"), ("SubClass", "01"), ("Protocol", "01")):
            (interface / ("bInterface" + name)).write_text(value)
        devices = {item["port"]: item for item in usb.discover()}
        self.assertEqual(devices["1-3"]["kind"], "bluetooth")
        self.assertEqual(devices["1-3"]["gamepads"], [])

    def test_unknown_receiver_is_only_in_explicit_all_devices_view(self):
        self.device("1-4", "1234:5678")
        self.assertNotIn("1-4", [item["port"] for item in usb.discover()])
        self.assertIn("1-4", [item["port"] for item in usb.discover(all_devices=True)])

    def test_malformed_input_capability_does_not_hide_other_devices(self):
        node = self.gamepad(self.pad)
        (node / "capabilities/key").write_text("broken " * 6)
        self.assertEqual(usb.discover()[0]["port"], "1-11.2")
        self.assertEqual(usb.discover()[0]["gamepads"], [])

    def test_status_distinguishes_live_and_persisted_off_and_observe_only_hub(self):
        helper.transact(self.request(state="disabled", parents=False))
        device = usb.discover()[0]
        status = wake.status(device)
        self.assertEqual(status["saved_state"], "disabled")
        self.assertTrue(status["persistent"])
        self.assertTrue(status["manageable"])
        hub = next(item for item in usb.discover(True) if item["port"] == "1-11")
        self.assertFalse(wake.status(hub)["manageable"])

    def test_human_device_list_separates_live_and_saved_policy_and_shows_stale_owner(self):
        helper.transact(self.request(parents=False))
        output = StringIO()
        with redirect_stdout(output):
            usb._list(Namespace(json=False, all=False))
        self.assertIn("Device type: Known receiver", output.getvalue())
        self.assertIn("Wake: enabled", output.getvalue())
        self.assertIn("Saved wake: enabled (persistent)", output.getvalue())
        (self.pad / "idProduct").write_text("9999")
        (self.pad / "power/wakeup").write_text("disabled\n")
        output = StringIO()
        with redirect_stdout(output):
            usb._list(Namespace(json=False, all=False))
        self.assertIn("Wake: disabled", output.getvalue())
        self.assertIn("Saved wake: enabled (persistent; for 2dc8:2031)", output.getvalue())
        self.assertIn("Wake settings: The saved policy belongs to a different device", output.getvalue())


class TransactionTests(Topology):
    def test_on_off_and_undo_restore_originals_and_replace_on_rule(self):
        helper.transact(self.request())
        self.assertEqual(helper.state("1-11.2"), "enabled")
        self.assertEqual(helper.state("1-11"), "enabled")
        helper.transact(self.request(state="disabled", parents=False))
        self.assertEqual(helper.state("1-11.2"), "disabled")
        self.assertEqual(helper.state("1-11"), "disabled")
        record = self.saved()
        self.assertEqual(len(record.nodes), 1)
        self.assertIn(b'ATTR{power/wakeup}="disabled"', record.data)
        helper.transact(self.request(action="undo", parents=False))
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))

    def test_off_is_not_undo_when_device_was_originally_enabled(self):
        (self.pad / "power/wakeup").write_text("enabled\n")
        helper.transact(self.request(state="disabled", parents=False))
        self.assertEqual(helper.state("1-11.2"), "disabled")
        self.assertEqual(self.saved().nodes[0].original, "enabled")
        helper.transact(self.request(action="undo", parents=False))
        self.assertEqual(helper.state("1-11.2"), "enabled")

    def test_shared_hub_stays_enabled_until_last_receiver_releases_it(self):
        self.device("1-11.3", "045e:028e", parent=self.hub)
        first = self.request()
        second = self.request(port="1-11.3", identity="045e:028e")
        helper.transact(first)
        helper.transact(second)
        self.assertEqual(self.saved("1-11.3").nodes[1].original, "disabled")
        helper.transact(dict(first, state="disabled", parents=False))
        self.assertEqual(helper.state("1-11"), "enabled")
        self.assertEqual(helper.state("1-11.3"), "enabled")
        helper.transact(dict(second, state="disabled", parents=False))
        self.assertEqual(helper.state("1-11"), "disabled")

    def test_legacy_record_migrates_without_losing_original_hub_state(self):
        nodes = (helper.Node("1-11.2", "2dc8:2031", "disabled"),
                 helper.Node("1-11", "05e3:0608", "disabled"))
        path = helper.paths("1-11.2")[1]
        path.write_bytes(helper.encode("1-11.2", nodes, True, legacy=True))
        for device in (self.pad, self.hub):
            (device / "power/wakeup").write_text("enabled\n")
        helper.transact(self.request(state="disabled", parents=False))
        self.assertTrue(self.saved().data.startswith(helper.MARKER.encode()))
        self.assertEqual(helper.state("1-11"), "disabled")
        self.assertEqual(self.saved().nodes[0].original, "disabled")

    def test_persistence_migration_removes_old_rule(self):
        helper.transact(self.request())
        helper.transact(self.request(persistent=False, parents=False))
        temporary, permanent = helper.paths("1-11.2")
        self.assertTrue(temporary.exists())
        self.assertFalse(permanent.exists())
        self.assertNotIn(b"ACTION", temporary.read_bytes())
        self.reload.assert_called()

    def test_stale_identity_or_direct_hub_request_writes_nothing(self):
        for request in (self.request(identity="2dc8:9999"),
                        self.request(port="1-11", identity="05e3:0608", state="disabled", parents=False)):
            with self.subTest(request=request), self.assertRaises((ValueError, RuntimeError)):
                helper.transact(request)
        self.assertEqual(helper.state("1-11.2"), "disabled")
        self.assertEqual(list(self.rules.iterdir()), [])

    def test_changed_parent_identity_after_authorization_is_rejected(self):
        request = self.request()
        (self.hub / "idProduct").write_text("9999")
        with self.assertRaisesRegex(RuntimeError, "hub path changed"):
            helper.transact(request)
        self.assertEqual(helper.state("1-11.2"), "disabled")
        self.assertEqual(list(self.rules.iterdir()), [])

    def test_status_binds_restore_to_saved_identity_when_port_was_reused(self):
        helper.transact(self.request(parents=False))
        (self.pad / "idProduct").write_text("9999")
        status = wake.status(usb.discover()[0])
        self.assertTrue(status["managed"])
        self.assertFalse(status["manageable"])
        self.assertEqual(status["managed_identity"], "2dc8:2031")

    def test_unknown_keys_path_traversal_and_nonboolean_options_are_rejected(self):
        requests = [dict(self.request(), path="/etc/shadow"),
                    dict(self.request(), port="../../etc/shadow"),
                    dict(self.request(), persistent="yes"),
                    dict(self.request(), protocol=True)]
        for request in requests:
            with self.subTest(request=request), self.assertRaises(ValueError):
                helper.validate(request)

    def test_write_failure_rolls_back_live_flags_and_saved_policy(self):
        real_set = helper._set
        failed = False

        def fail_once(node, target):
            nonlocal failed
            if node.port == "1-11" and not failed:
                failed = True
                raise OSError("simulated hub disappearance")
            return real_set(node, target)

        with patch.object(helper, "_set", side_effect=fail_once), self.assertRaisesRegex(OSError, "simulated"):
            helper.transact(self.request())
        self.assertEqual(helper.state("1-11.2"), "disabled")
        self.assertEqual(helper.state("1-11"), "disabled")
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))

    def test_failed_replacement_restores_exact_previous_policy(self):
        helper.transact(self.request())
        original = self.saved()
        real_set = helper._set
        failed = False

        def fail_once(node, target):
            nonlocal failed
            if node.port == "1-11" and target == "disabled" and not failed:
                failed = True
                raise RuntimeError("simulated restoration failure")
            return real_set(node, target)

        with patch.object(helper, "_set", side_effect=fail_once), self.assertRaisesRegex(RuntimeError, "simulated"):
            helper.transact(self.request(state="disabled", parents=False))
        self.assertEqual(self.saved(), original)
        self.assertEqual(helper.state("1-11.2"), "enabled")

    def test_failed_rollback_retains_journal_until_a_later_undo_succeeds(self):
        real_set = helper._set

        def fail_hub_and_rollback(node, target):
            if node.port == "1-11" and target == "enabled":
                raise OSError("hub write failed")
            if node.port == "1-11.2" and target == "disabled":
                raise OSError("rollback write failed")
            return real_set(node, target)

        with patch.object(helper, "_set", side_effect=fail_hub_and_rollback), self.assertRaisesRegex(RuntimeError, "Recovery incomplete"):
            helper.transact(self.request())
        self.assertIsNotNone(helper.read_journal("1-11.2"))
        self.assertTrue(helper.paths("1-11.2")[1].exists())
        with self.assertRaisesRegex(ValueError, "interrupted"):
            helper.plan(self.request())
        helper.transact(self.request(action="undo", parents=False))
        self.assertIsNone(helper.read_journal("1-11.2"))
        self.assertEqual(helper.state("1-11.2"), "disabled")
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))

    def test_interrupted_migration_recovers_both_files_before_undo(self):
        helper.transact(self.request())
        replacement = self.request(persistent=False, parents=False)
        reviewed = helper.plan(replacement)
        before = [(node, helper.current(node.port, node.identity)) for node, _ in reviewed["changes"]]
        helper._write_journal(reviewed, before)
        helper._atomic_write(reviewed["path"], helper.encode("1-11.2", reviewed["nodes"], False))
        self.assertTrue(all(path.exists() for path in helper.paths("1-11.2")))
        helper.transact(self.request(action="undo", parents=False))
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))
        self.assertEqual(helper.state("1-11"), "disabled")

    def test_legacy_dual_records_can_be_restored_if_baselines_agree(self):
        nodes = (helper.Node("1-11.2", "2dc8:2031", "disabled"),)
        for persistent, path in enumerate(helper.paths("1-11.2")):
            path.write_bytes(helper.encode("1-11.2", nodes, bool(persistent), legacy=True))
        (self.pad / "power/wakeup").write_text("enabled\n")
        helper.transact(self.request(action="undo", parents=False))
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))
        self.assertEqual(helper.state("1-11.2"), "disabled")

    def test_stale_undo_identity_cannot_remove_replacement_policy(self):
        helper.transact(self.request())
        with self.assertRaisesRegex(ValueError, "changed identity"):
            helper.transact(self.request(action="undo", parents=False, identity="2dc8:9999"))
        self.assertTrue(helper.paths("1-11.2")[1].exists())

    def test_other_device_cannot_claim_hub_until_interrupted_change_is_recovered(self):
        self.device("1-11.3", "045e:028e", parent=self.hub)
        reviewed = helper.plan(self.request())
        before = [(node, helper.current(node.port, node.identity)) for node, _ in reviewed["changes"]]
        helper._write_journal(reviewed, before)
        second = self.request(port="1-11.3", identity="045e:028e")
        with self.assertRaisesRegex(ValueError, "1-11.2 needs recovery"):
            helper.transact(second)
        helper.transact(self.request(action="undo", parents=False))
        helper.transact(second)
        self.assertEqual(helper.state("1-11.3"), "enabled")
        self.assertEqual(helper.state("1-11"), "enabled")

    def test_unplugged_undo_reload_failure_keeps_metadata_recovery(self):
        helper.transact(self.request(parents=False))
        original = self.saved()
        (self.pad / "idProduct").write_text("9999")
        self.reload.side_effect = RuntimeError("reload failed")
        with self.assertRaisesRegex(RuntimeError, "Recovery incomplete"):
            helper.transact(self.request(action="undo", parents=False))
        self.assertEqual(self.saved(), original)
        self.assertIsNotNone(helper.read_journal("1-11.2"))
        self.reload.side_effect = None
        helper.transact(self.request(action="undo", parents=False))
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))
        self.assertIsNone(helper.read_journal("1-11.2"))

    def test_unsafe_or_modified_rules_are_never_overwritten(self):
        path = helper.paths("1-11.2")[1]
        path.write_bytes(helper.encode("1-11.2", (helper.Node("1-11.2", "2dc8:2031", "disabled"),), True))
        path.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "unsafe"):
            helper.transact(self.request())
        path.chmod(0o644)
        path.write_bytes(path.read_bytes() + b"# modified\n")
        with self.assertRaisesRegex(ValueError, "modified"):
            helper.transact(self.request())

    def test_symlink_rule_is_never_followed(self):
        outside = self.root / "unrelated"
        outside.write_text("keep this")
        helper.paths("1-11.2")[1].symlink_to(outside)
        with self.assertRaises(OSError):
            helper.transact(self.request())
        self.assertEqual(outside.read_text(), "keep this")

    def test_undo_skips_replaced_hardware(self):
        helper.transact(self.request(parents=False))
        (self.pad / "idProduct").write_text("9999")
        helper.transact(self.request(action="undo", parents=False))
        self.assertEqual(helper.state("1-11.2"), "enabled")
        self.assertFalse(any(path.exists() for path in helper.paths("1-11.2")))


class SharedRootWakeTests(Topology):
    def setUp(self):
        super().setUp()
        self.shared = self.root_hub("usb3", "0000:00:14.0")
        self.receiver = self.device("3-1", "2dc8:310b", parent=self.shared)
        (self.receiver / "product").write_text("8BitDo Pro 3 Receiver")
        (self.receiver / "power/wakeup").unlink()
        self.key = self.status()["key"]

    def root_hub(self, bus, address, state="disabled"):
        host = self.root / "devices" / address
        host.mkdir(exist_ok=True)
        for attribute, value in (("vendor", "0x8086"), ("device", "0xa36d"), ("class", "0x0c0330")):
            (host / attribute).write_text(value)
        return self.device(bus, "1d6b:0002", parent=host, kind="09", wake_state=state)

    def status(self):
        hub, = helper.shared_hubs()
        return hub

    def enable(self):
        return helper.shared_request(self.key, port="3-1", identity=helper.identity("3-1"))

    def rule(self):
        path, = self.rules.glob("*pudgypad*rules")
        return path

    def test_opt_in_persists_for_the_host_and_restores_after_bus_renumber_and_unplug(self):
        helper.transact(self.request())  # An independent receiver and external hub.
        other = self.saved()
        self.assertFalse(self.status()["managed"])
        self.assertEqual(helper.state("usb3"), "disabled")
        helper.transact(self.enable())
        rule = self.rule()
        contents = rule.read_text()
        for match in ('ACTION=="add"', 'KERNELS=="0000:00:14.0"', 'ATTRS{vendor}=="0x8086"',
                      'ATTRS{device}=="0xa36d"', 'ATTR{idVendor}=="1d6b"', 'ATTR{idProduct}=="0002"',
                      'ATTR{power/wakeup}="enabled"'):
            self.assertIn(match, contents)
        self.assertNotIn('KERNEL=="usb3"', contents)
        self.assertEqual(helper.state("usb3"), "enabled")
        self.assertFalse((self.receiver / "power/wakeup").exists())

        # Another controller now has the old bus number. The receiver is unplugged.
        (self.bus / "3-1").unlink()
        (self.bus / "usb3").unlink()
        self.shared.rename(self.root / "previous-boot")
        self.root_hub("usb3", "0000:01:00.0", "enabled")
        self.root_hub("usb5", "0000:00:14.0", "enabled")
        status = self.status()
        self.assertTrue(status["managed"])
        self.assertEqual((status["key"], status["hub"], status["ports"]), (self.key, "usb5", []))
        self.assertEqual(status["original"], "disabled")
        helper.transact(helper.shared_request(self.key))
        self.assertFalse(rule.exists())
        self.assertEqual(helper.state("usb5"), "disabled")
        self.assertEqual(helper.state("usb3"), "enabled")
        self.assertEqual(self.saved(), other)
        self.assertEqual(helper.state("1-11"), "enabled")

    def test_reapplying_from_another_receiver_keeps_one_rule_and_the_first_original(self):
        helper.transact(self.enable())
        original = self.rule().read_bytes()
        second = self.device("3-2", "2dc8:3109", parent=self.shared)
        (second / "product").write_text("8BitDo Pro 3 Receiver")
        self.assertEqual(self.status()["ports"], ["3-1", "3-2"])
        helper.transact(helper.shared_request(self.key, port="3-2", identity="2dc8:3109"))
        self.assertEqual(self.rule().read_bytes(), original)
        helper.transact(helper.shared_request(self.key))
        self.assertEqual(helper.state("usb3"), "disabled")

    def test_idle_receiver_and_initially_enabled_root_restore_to_enabled(self):
        (self.receiver / "idProduct").write_text("3109")
        (self.shared / "power/wakeup").write_text("enabled\n")
        self.assertEqual(self.status()["ports"], ["3-1"])
        helper.transact(self.enable())
        self.assertEqual(self.status()["original"], "enabled")
        (self.shared / "power/wakeup").write_text("disabled\n")
        helper.transact(helper.shared_request(self.key))
        self.assertEqual(helper.state("usb3"), "enabled")
        self.assertFalse(self.status()["managed"])
        self.assertEqual(list(self.rules.iterdir()), [])

    def test_direct_wireless_adapters_share_the_same_reversible_policy(self):
        for product_id, name in (("3100", "8BitDo Receiver"), ("3105", "8BitDo Adapter 2"),
                                 ("3106", "8BitDo Receiver")):
            with self.subTest(product_id=product_id):
                (self.receiver / "idProduct").write_text(product_id)
                (self.receiver / "product").write_text(name)
                request = self.enable()
                self.assertEqual(request["product"], name.casefold())
                self.assertEqual(self.status()["ports"], ["3-1"])
                device = usb.selected("3-1")
                self.assertEqual(wake.shared_root(device)["state"], "disabled")
                helper.transact(request)
                self.assertEqual(helper.state("usb3"), "enabled")
                self.assertFalse((self.receiver / "power/wakeup").exists())
                (self.receiver / "idProduct").write_text("3107")
                (self.receiver / "product").write_text("IDLE")
                self.assertEqual(self.status()["ports"], [])
                self.assertIsNone(wake.shared_root(device))
                helper.transact(helper.shared_request(self.key))
                self.assertEqual(helper.state("usb3"), "disabled")
                self.assertEqual(helper.shared_hubs(), [])

    def test_ambiguous_or_changed_adapters_cannot_grant_shared_hub_wake(self):
        (self.receiver / "idProduct").write_text("3106")
        (self.receiver / "product").write_text("8BitDo Receiver")
        reviewed = self.enable()
        (self.receiver / "product").write_text("8BitDo Wireless Adapter")
        with self.assertRaises(ValueError):
            helper.transact(reviewed)
        for product_id, name in (("3106", "8BitDo Ultimate Wireless Controller for PC"),
                                 ("3106", "8BitDo Receiver copy"), ("3107", "IDLE"),
                                 ("3106", "8BitDo Pro 3 Receiver"), ("310b", "8BitDo Receiver"),
                                 ("ffff", "8BitDo Receiver")):
            with self.subTest(product_id=product_id, name=name):
                (self.receiver / "idProduct").write_text(product_id)
                (self.receiver / "product").write_text(name)
                self.assertEqual(helper.shared_hubs(), [])
                with self.assertRaises(ValueError):
                    helper.transact(reviewed)
        dock = self.device("3-4", "05e3:0608", parent=self.shared, kind="09")
        nested = self.device("3-4.1", "2dc8:3106", parent=dock)
        (nested / "product").write_text("8BitDo Receiver")
        self.assertEqual(helper.shared_hubs(), [])
        self.assertEqual(helper.state("usb3"), "disabled")
        self.assertEqual(list(self.rules.iterdir()), [])
        self.reload.assert_not_called()

    def test_docked_receiver_and_another_product_with_the_same_id_are_ineligible(self):
        (self.receiver / "product").write_text("Different receiver")
        dock = self.device("3-4", "05e3:0608", parent=self.shared, kind="09")
        nested = self.device("3-4.1", "2dc8:310b", parent=dock)
        (nested / "product").write_text("8BitDo Pro 3 Receiver")
        self.assertEqual(helper.shared_hubs(), [])
        for port in ("3-1", "3-4.1"):
            with self.subTest(port=port), self.assertRaises((ValueError, RuntimeError)):
                helper.transact(helper.shared_request(self.key, port=port, identity="2dc8:310b"))
        self.assertEqual(helper.state("usb3"), "disabled")
        self.assertEqual(list(self.rules.iterdir()), [])

    def test_authorization_rechecks_the_receiver_host_and_live_original(self):
        request = self.enable()
        for attribute, replacement in ((self.receiver / "idProduct", "3109"),
                                       (self.shared.parent / "device", "0x9999"),
                                       (self.shared / "idProduct", "0003"),
                                       (self.shared / "power/wakeup", "enabled")):
            original = attribute.read_text()
            attribute.write_text(replacement)
            with self.subTest(attribute=attribute), self.assertRaises((ValueError, RuntimeError)):
                helper.transact(request)
            self.assertEqual(attribute.read_text(), replacement)
            attribute.write_text(original)
        for extra in ({"protocol": True}, {"path": "../../elsewhere"}, {"parents": True}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                helper.transact(dict(request, **extra))
        self.assertEqual(list(self.rules.iterdir()), [])
        self.reload.assert_not_called()

    def test_restore_refuses_modified_or_unsafe_rule(self):
        helper.transact(self.enable())
        request = helper.shared_request(self.key)
        rule = self.rule()
        original = rule.read_bytes()
        for mode, data in ((0o666, original), (0o644, original + b"# edited\n")):
            rule.write_bytes(data)
            rule.chmod(mode)
            with self.subTest(mode=mode), self.assertRaises((ValueError, RuntimeError)):
                helper.transact(request)
            self.assertEqual(rule.read_bytes(), data)
            self.assertEqual(helper.state("usb3"), "enabled")

    def test_reload_failure_rolls_back_opt_in_and_restore(self):
        self.reload.side_effect = [RuntimeError("reload failed"), None]
        with self.assertRaisesRegex(RuntimeError, "reload failed"):
            helper.transact(self.enable())
        self.assertEqual(list(self.rules.iterdir()), [])
        self.assertEqual(helper.state("usb3"), "disabled")
        self.reload.side_effect = None
        helper.transact(self.enable())
        original = self.rule().read_bytes()
        self.reload.side_effect = [RuntimeError("reload failed"), None]
        with self.assertRaisesRegex(RuntimeError, "reload failed"):
            helper.transact(helper.shared_request(self.key))
        self.assertEqual(self.rule().read_bytes(), original)
        self.assertEqual(helper.state("usb3"), "enabled")

    def replace_controller_during_reload(self):
        self.reload.side_effect = None
        live = helper.state("usb3")
        (self.bus / "usb3").unlink()
        (self.bus / "3-1").unlink()
        self.root_hub("usb3", "0000:01:00.0", live)
        raise RuntimeError("controller replaced")

    def test_interrupted_enable_removes_rule_without_touching_replacement_hub(self):
        self.reload.side_effect = self.replace_controller_during_reload
        with self.assertRaisesRegex(RuntimeError, "controller replaced"):
            helper.transact(self.enable())
        self.assertEqual(list(self.rules.iterdir()), [])
        self.assertEqual(helper.state("usb3"), "enabled")

    def test_interrupted_restore_keeps_rule_without_touching_replacement_hub(self):
        helper.transact(self.enable())
        original = self.rule().read_bytes()
        self.reload.side_effect = self.replace_controller_during_reload
        with self.assertRaisesRegex(RuntimeError, "controller replaced"):
            helper.transact(helper.shared_request(self.key))
        self.assertEqual(self.rule().read_bytes(), original)
        self.assertEqual(helper.state("usb3"), "disabled")


class AuthorizationTests(unittest.TestCase):
    def test_graphical_auth_has_no_terminal_fallback_or_subprocess_timeout(self):
        result = subprocess.CompletedProcess([], 0, b"done", b"")
        with patch.object(wake.os, "geteuid", return_value=1000), \
                patch.object(wake, "_binary", side_effect=lambda name: "/usr/bin/" + name), \
                patch.object(wake.subprocess, "run", return_value=result) as run:
            self.assertEqual(wake._authorize(["/usr/bin/python3", "-I", "-S", "/usr/libexec/button-buddy-wake-helper"], True, b"{}"), "done")
        self.assertEqual(run.call_args.args[0][:2], ["/usr/bin/pkexec", "--disable-internal-agent"])
        self.assertNotIn("timeout", run.call_args.kwargs)
        self.assertEqual(run.call_args.kwargs["input"], b"{}")

    def test_cancelled_authorization_is_a_clear_error(self):
        with patch.object(wake.os, "geteuid", return_value=1000), \
                patch.object(wake, "_binary", return_value="/usr/bin/pkexec"), \
                patch.object(wake.subprocess, "run", return_value=subprocess.CompletedProcess([], 126, b"", b"")), \
                self.assertRaisesRegex(RuntimeError, "cancelled"):
            wake._authorize(["/usr/libexec/button-buddy-wake-helper"], True)

    def test_local_helper_mismatch_is_not_overwritten_or_executed(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            installed = root / "helper"
            installed.write_text("unknown code")
            with patch.object(wake, "PACKAGED_HELPER", root / "missing"), \
                    patch.object(wake, "LOCAL_HELPER", installed), \
                    patch.object(wake, "_trusted_path"), \
                    patch.object(wake, "_authorize") as authorize, \
                    self.assertRaisesRegex(RuntimeError, "differs"):
                wake._installed_helper(True)
            authorize.assert_not_called()

    def test_unmodified_managed_helper_can_be_updated_with_fresh_authorization(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            installed, source = root / "helper", root / "source"
            installed.write_bytes(b"old bounded helper")
            source.write_bytes(b"new bounded helper")
            old_digest = hashlib.sha256(installed.read_bytes()).hexdigest()
            with patch.object(wake, "PACKAGED_HELPER", root / "missing"), \
                    patch.object(wake, "LOCAL_HELPER", installed), \
                    patch.object(wake, "SOURCE_HELPER", source), \
                    patch.object(wake, "_trusted_path"), \
                    patch.object(helper, "receipt_digest", return_value=old_digest), \
                    patch.object(wake, "_binary", return_value="/usr/bin/install"), \
                    patch.object(wake, "_authorize", side_effect=lambda *args: installed.write_bytes(source.read_bytes())) as authorize:
                self.assertEqual(wake._installed_helper(True), installed)
            self.assertEqual(installed.read_bytes(), source.read_bytes())
            self.assertEqual(authorize.call_count, 1)
            self.assertEqual(authorize.call_args.args[0][-2:], [str(source), str(installed)])

    def test_writable_symlink_or_unowned_helper_leaf_is_rejected(self):
        path = Path("/fixed/system/helper")
        directory = os.stat_result((stat.S_IFDIR | 0o755, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        for mode, owner in ((stat.S_IFREG | 0o666, 0), (stat.S_IFLNK | 0o777, 0),
                            (stat.S_IFREG | 0o755, 1000)):
            leaf = os.stat_result((mode, 0, 0, 1, owner, 0, 0, 0, 0, 0))
            with self.subTest(mode=mode, owner=owner), \
                    patch.object(Path, "lstat", autospec=True, side_effect=lambda item: leaf if item == path else directory), \
                    self.assertRaisesRegex(RuntimeError, "unsafe.*helper"):
                wake._trusted_path(path)
        safe = os.stat_result((stat.S_IFREG | 0o755, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        with patch.object(Path, "lstat", autospec=True, side_effect=lambda item: safe if item == path else directory):
            wake._trusted_path(path)


class ReceiptTests(Topology):
    def test_receipt_requires_canonical_bytes_and_safe_file(self):
        path = self.root / "helper.sha256"
        digest = hashlib.sha256(b"approved helper").hexdigest()
        data = (helper.RECEIPT_HEADER + digest + "\n").encode("ascii")
        path.write_bytes(data)
        self.assertEqual(helper.receipt_digest(path), digest)
        for invalid in (data + b"edited", b"unknown\n" + digest.encode(), data + b"x" * 1024):
            path.write_bytes(invalid)
            with self.assertRaisesRegex(ValueError, "Modified"):
                helper.receipt_digest(path)
        path.write_bytes(data)
        path.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            helper.receipt_digest(path)
        path.unlink()
        target = self.root / "receipt-target"
        target.write_bytes(data)
        path.symlink_to(target)
        with self.assertRaises(OSError):
            helper.receipt_digest(path)
