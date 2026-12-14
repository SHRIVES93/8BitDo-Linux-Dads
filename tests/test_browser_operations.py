"""Durable browser admission across origins, process death and queue races."""
from contextlib import ExitStack
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from src.button_buddy import config, operations


REQUEST = {"api_version": 1, "action": "profile_save", "parameters": {"nickname": "private-controller-label"}}
RESPONSE = {"api_version": 1, "ok": True, "result": {"message": "private-complete-result"}}


def _admit_worker(config_path, operation_id, pipe, *, crash=False):
    config.CONFIG = Path(config_path)
    pipe.send("ready")
    pipe.recv()
    admitted = operations.browser_admit(operation_id, REQUEST)
    if crash:
        os._exit(19)
    pipe.send(admitted)


def _execute_worker(config_path, operation_id, pipe, *, delayed=False):
    config.CONFIG = Path(config_path)
    if delayed:
        pipe.send("ready")
        pipe.recv()

    def effect():
        with (config.CONFIG.parent / "effects.txt").open("a") as output:
            output.write("effect\n")
            output.flush()
            os.fsync(output.fileno())
        pipe.send("applied")
        pipe.recv()
        return RESPONSE

    try:
        pipe.send(operations.execute(operation_id, REQUEST, effect))
    except operations.OperationError as exc:
        pipe.send({"code": exc.code})


class BrowserOperationTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="browser receipts ")))
        stack.enter_context(patch.object(config, "CONFIG", self.root / "preferences/config"))
        self.directory = config.CONFIG.parent / "operations"
        self.database = self.directory / "ledger.sqlite3"
        self.operation_id = str(uuid4())

    def error(self, code, function, *args, **kwargs):
        with self.assertRaises(operations.OperationError) as raised:
            function(*args, **kwargs)
        self.assertEqual(raised.exception.code, code)

    def process(self, target, operation_id=None, **kwargs):
        context = multiprocessing.get_context("fork")
        parent, child = context.Pipe()
        process = context.Process(target=target, args=(config.CONFIG, operation_id or self.operation_id, child), kwargs=kwargs)
        process.start()
        child.close()

        def cleanup():
            if process.is_alive():
                process.kill()
            process.join(timeout=5)
            parent.close()

        self.addCleanup(cleanup)
        return process, parent

    def receive(self, pipe):
        self.assertTrue(pipe.poll(5), "worker did not reach its expected state")
        return pipe.recv()

    def test_empty_discovery_and_local_only_ack_do_not_create_storage(self):
        self.assertEqual(operations.browser_list(), {"operations": [], "next_cursor": None})
        self.assertEqual(operations.browser_ack(self.operation_id), {
            "operation_id": self.operation_id, "state": "not_found", "acknowledged": True})
        self.assertFalse(config.CONFIG.parent.exists())

    def test_admission_accepts_only_canonical_bounded_intent_without_transport_or_ack(self):
        invalid = [None, {}, {**REQUEST, "extra": True}, {**REQUEST, "api_version": True},
                   {**REQUEST, "action": "operation_ack"}, {**REQUEST, "action": "../action"},
                   {**REQUEST, "parameters": []},
                   {**REQUEST, "parameters": {"operation_id": self.operation_id}},
                   {**REQUEST, "parameters": {"invalid": float("nan")}},
                   {**REQUEST, "parameters": {"large": "x" * operations.MAX_REQUEST_BYTES}}]
        for value in invalid:
            with self.subTest(value_type=type(value)):
                self.error("invalid_operation_request", operations.browser_admit, self.operation_id, value)
        for value in ("../id", self.operation_id.upper(), None):
            self.error("invalid_operation_id", operations.browser_admit, value, REQUEST)
        self.assertFalse(config.CONFIG.parent.exists())

    def test_admission_is_durable_before_acceptance_and_never_saves_a_replayable_job(self):
        self.assertTrue(operations.browser_admit(self.operation_id, REQUEST))
        self.assertIsNone(operations.query(self.operation_id))
        result = operations.browser_list()
        self.assertEqual(result["operations"][0]["operation_id"], self.operation_id)
        self.assertEqual(result["operations"][0]["state"], "not_found")
        self.assertEqual(result["operations"][0]["action"], "profile_save")
        self.assertNotIn("private-controller-label", json.dumps(result))
        self.assertNotIn(b"private-controller-label", self.database.read_bytes())
        with sqlite3.connect(self.database) as database:
            row = database.execute("SELECT * FROM browser_requests").fetchone()
            self.assertEqual(len(row), 5)
            self.assertEqual(database.execute("SELECT COUNT(*) FROM operations").fetchone()[0], 0)
        self.assertEqual(self.directory.stat().st_mode & 0o777, 0o700)
        self.assertTrue(all(path.stat().st_mode & 0o777 == 0o600 for path in self.directory.iterdir()))

    def test_duplicate_intent_never_becomes_new_even_when_unstarted_or_acknowledged(self):
        self.assertTrue(operations.browser_admit(self.operation_id, REQUEST))
        reordered = {"parameters": REQUEST["parameters"], "action": REQUEST["action"], "api_version": 1}
        self.assertFalse(operations.browser_admit(self.operation_id, reordered))
        changed = {**REQUEST, "parameters": {"nickname": "different"}}
        self.error("operation_conflict", operations.browser_admit, self.operation_id, changed)
        operations.browser_ack(self.operation_id)
        self.assertFalse(operations.browser_admit(self.operation_id, REQUEST))
        self.error("operation_conflict", operations.browser_admit, self.operation_id, changed)
        self.assertEqual(operations.browser_list()["operations"], [])

    def test_v1_receipt_schema_and_old_queries_remain_unchanged(self):
        receipt = operations.execute(self.operation_id, REQUEST, lambda: RESPONSE)
        with sqlite3.connect(self.database) as database:
            schema = database.execute("SELECT sql FROM sqlite_master WHERE name='operations'").fetchone()[0]
            self.assertIsNone(database.execute("SELECT sql FROM sqlite_master WHERE name='browser_requests'").fetchone())
        self.assertEqual(operations.browser_list()["operations"], [])
        with sqlite3.connect(self.database) as database:
            self.assertIsNone(database.execute("SELECT sql FROM sqlite_master WHERE name='browser_requests'").fetchone())
        self.assertFalse(operations.browser_admit(self.operation_id, REQUEST))
        with sqlite3.connect(self.database) as database:
            self.assertEqual(database.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(database.execute("SELECT sql FROM sqlite_master WHERE name='operations'").fetchone()[0], schema)
        self.assertEqual(operations.query(self.operation_id), receipt)
        self.assertEqual(operations.browser_list()["operations"][0]["state"], "completed")
        self.error("operation_conflict", operations.browser_admit, self.operation_id,
                   {**REQUEST, "parameters": {"different": True}})

    def test_simultaneous_services_admit_one_uuid_once(self):
        first, one = self.process(_admit_worker)
        second, two = self.process(_admit_worker)
        self.assertEqual(self.receive(one), "ready")
        self.assertEqual(self.receive(two), "ready")
        one.send("admit")
        two.send("admit")
        self.assertEqual(sorted((self.receive(one), self.receive(two))), [False, True])
        first.join(timeout=5)
        second.join(timeout=5)
        self.assertEqual(len(operations.browser_list()["operations"]), 1)

    def test_service_crash_after_admission_is_discoverable_and_not_permission_to_requeue(self):
        process, pipe = self.process(_admit_worker, crash=True)
        self.assertEqual(self.receive(pipe), "ready")
        pipe.send("admit")
        process.join(timeout=5)
        self.assertEqual(process.exitcode, 19)
        self.assertEqual(operations.browser_list()["operations"][0]["state"], "not_found")
        self.assertFalse(operations.browser_admit(self.operation_id, REQUEST))
        self.assertFalse((config.CONFIG.parent / "effects.txt").exists())

    def test_live_owner_is_listed_running_and_cannot_be_acknowledged(self):
        operations.browser_admit(self.operation_id, REQUEST)
        process, pipe = self.process(_execute_worker)
        self.assertEqual(self.receive(pipe), "applied")
        self.assertEqual(operations.browser_list()["operations"][0]["state"], "running")
        self.error("operation_running", operations.browser_ack, self.operation_id)
        pipe.send("complete")
        receipt = self.receive(pipe)
        process.join(timeout=5)
        self.assertEqual(operations.browser_list()["operations"][0]["state"], "completed")
        summary = operations.browser_ack(self.operation_id)
        self.assertEqual(summary["state"], "completed")
        self.assertEqual(operations.browser_list()["operations"], [])
        self.assertEqual(operations.query(self.operation_id), receipt)
        duplicate = Mock()
        self.assertEqual(operations.execute(self.operation_id, REQUEST, duplicate), receipt)
        duplicate.assert_not_called()
        self.assertEqual((config.CONFIG.parent / "effects.txt").read_text(), "effect\n")

    def test_killed_owner_reconciles_to_unknown_without_repeating_its_effect(self):
        operations.browser_admit(self.operation_id, REQUEST)
        process, pipe = self.process(_execute_worker)
        self.assertEqual(self.receive(pipe), "applied")
        process.kill()
        process.join(timeout=5)
        self.assertEqual(operations.browser_list()["operations"][0]["state"], "outcome_unknown")
        self.assertFalse(operations.browser_admit(self.operation_id, REQUEST))
        operations.browser_ack(self.operation_id)
        duplicate = Mock()
        self.assertEqual(operations.execute(self.operation_id, REQUEST, duplicate)["state"], "outcome_unknown")
        duplicate.assert_not_called()
        self.assertEqual((config.CONFIG.parent / "effects.txt").read_text(), "effect\n")

    def test_acknowledgement_wins_race_with_delayed_execution_and_releases_only_unstarted_reservation(self):
        with patch.object(operations, "MAX_RESERVED_BYTES", operations.MAX_RESULT_BYTES):
            operations.browser_admit(self.operation_id, REQUEST)
            next_id = str(uuid4())
            self.error("operation_store_full", operations.browser_admit, next_id, REQUEST)
            process, pipe = self.process(_execute_worker, delayed=True)
            self.assertEqual(self.receive(pipe), "ready")
            self.assertEqual(operations.browser_ack(self.operation_id)["state"], "not_found")
            self.assertTrue(operations.browser_admit(next_id, REQUEST))
            pipe.send("execute")
            self.assertEqual(self.receive(pipe), {"code": "operation_acknowledged"})
            process.join(timeout=5)
        self.assertFalse((config.CONFIG.parent / "effects.txt").exists())
        self.assertIsNone(operations.query(self.operation_id))

    def test_legacy_execution_cannot_consume_slots_reserved_for_browser_admissions(self):
        second = str(uuid4())
        callback = Mock(return_value=RESPONSE)
        with patch.object(operations, "MAX_RECORDS", 2):
            operations.browser_admit(self.operation_id, REQUEST)
            operations.browser_admit(second, REQUEST)
            self.error("operation_store_full", operations.execute, str(uuid4()), REQUEST, callback)
            self.assertEqual(operations.execute(self.operation_id, REQUEST, callback)["state"], "completed")
            self.error("operation_store_full", operations.execute, str(uuid4()), REQUEST, callback)
            self.assertEqual(operations.execute(second, REQUEST, callback)["state"], "completed")
            operations.browser_ack(self.operation_id)
            self.error("operation_store_full", operations.execute, str(uuid4()), REQUEST, callback)
        self.assertEqual(callback.call_count, 2)

    def test_result_byte_reservations_cover_unstarted_intents(self):
        callback = Mock(return_value=RESPONSE)
        with patch.object(operations, "MAX_RESERVED_BYTES", 2 * operations.MAX_RESULT_BYTES):
            second = str(uuid4())
            operations.browser_admit(self.operation_id, REQUEST)
            operations.browser_admit(second, REQUEST)
            self.error("operation_store_full", operations.execute, str(uuid4()), REQUEST, callback)
            operations.execute(self.operation_id, REQUEST, callback)
            self.error("operation_store_full", operations.execute, str(uuid4()), REQUEST, callback)
            operations.execute(second, REQUEST, callback)
            self.assertTrue(operations.browser_admit(str(uuid4()), REQUEST))
        self.assertEqual(callback.call_count, 2)

    def test_acknowledged_admissions_are_retained_at_capacity_and_never_evict_ids(self):
        with patch.object(operations, "MAX_RECORDS", 1):
            operations.browser_admit(self.operation_id, REQUEST)
            operations.browser_ack(self.operation_id)
            self.error("operation_store_full", operations.browser_admit, str(uuid4()), REQUEST)
            self.assertFalse(operations.browser_admit(self.operation_id, REQUEST))
        with sqlite3.connect(self.database) as database:
            self.assertEqual(database.execute("SELECT COUNT(*) FROM browser_requests").fetchone()[0], 1)

    def test_stable_pages_survive_acknowledgements_and_concurrent_new_admission(self):
        ids = [self.operation_id, str(uuid4()), str(uuid4()), str(uuid4())]
        for identity in ids[:3]:
            operations.browser_admit(identity, REQUEST)
        first = operations.browser_list(limit=2)
        self.assertEqual([item["operation_id"] for item in first["operations"]], ids[:2])
        self.assertRegex(first["next_cursor"], r"^2:[0-9a-f-]{36}$")
        for identity in ids[:2]:
            operations.browser_ack(identity)
        operations.browser_admit(ids[3], REQUEST)
        second = operations.browser_list(limit=2, cursor=first["next_cursor"])
        self.assertEqual([item["operation_id"] for item in second["operations"]], ids[2:])
        self.assertIsNone(second["next_cursor"])

    def test_cursor_must_match_both_stored_position_and_uuid(self):
        operations.browser_admit(self.operation_id, REQUEST)
        for cursor in ("0:" + self.operation_id, "01:" + self.operation_id, "2:" + self.operation_id,
                       "1:" + str(uuid4()), "../ledger", "1;DROP TABLE:" + self.operation_id,
                       "9223372036854775808:" + self.operation_id, 1):
            self.error("invalid_operation_cursor", operations.browser_list, cursor=cursor)
        for limit in (0, -1, 201, True, "1"):
            self.error("invalid_operation_page", operations.browser_list, limit=limit)
        self.assertEqual(len(operations.browser_list()["operations"]), 1)

    def test_discovery_does_not_include_saved_results_parameters_or_labels(self):
        operations.browser_admit(self.operation_id, REQUEST)
        operations.execute(self.operation_id, REQUEST, lambda: RESPONSE)
        result = operations.browser_list()
        self.assertEqual(set(result["operations"][0]), {"operation_id", "action", "state", "created_at", "updated_at"})
        self.assertNotIn("private", json.dumps(result))
        operations.browser_ack(self.operation_id)
        operations.browser_ack(self.operation_id)
        self.assertEqual(operations.query(self.operation_id)["result"], RESPONSE)
        with sqlite3.connect(self.database) as database:
            self.assertEqual(database.execute("SELECT COUNT(*) FROM operations").fetchone()[0], 1)

    def test_failed_admission_sync_keeps_intent_for_inspection_instead_of_requeue(self):
        actual = operations._sync_directory

        def sync(path):
            if path == self.directory and self.database.exists():
                with sqlite3.connect(self.database) as database:
                    table = database.execute("SELECT 1 FROM sqlite_master WHERE name='browser_requests'").fetchone()
                    if table and database.execute("SELECT COUNT(*) FROM browser_requests").fetchone()[0]:
                        raise OSError("simulated sync failure after durable admission")
            return actual(path)

        with patch.object(operations, "_sync_directory", side_effect=sync):
            self.error("operation_store_unavailable", operations.browser_admit, self.operation_id, REQUEST)
        self.assertFalse(operations.browser_admit(self.operation_id, REQUEST))
        self.assertEqual(operations.browser_list()["operations"][0]["state"], "not_found")

    def test_ack_of_legacy_running_receipt_refuses_even_without_admission(self):
        process, pipe = self.process(_execute_worker)
        self.assertEqual(self.receive(pipe), "applied")
        self.error("operation_running", operations.browser_ack, self.operation_id)
        pipe.send("complete")
        self.receive(pipe)
        process.join(timeout=5)
        self.assertEqual(operations.browser_ack(self.operation_id)["state"], "completed")
        with sqlite3.connect(self.database) as database:
            self.assertIsNone(database.execute("SELECT 1 FROM sqlite_master WHERE name='browser_requests'").fetchone())

    def test_admitted_fingerprint_and_ack_are_enforced_at_delayed_execute_boundary(self):
        operations.browser_admit(self.operation_id, REQUEST)
        callback = Mock()
        self.error("operation_conflict", operations.execute, self.operation_id,
                   {**REQUEST, "parameters": {"nickname": "replacement"}}, callback)
        operations.browser_ack(self.operation_id)
        self.error("operation_acknowledged", operations.execute, self.operation_id, REQUEST, callback)
        callback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
