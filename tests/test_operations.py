"""Exercise durable receipts, real process ownership and interruption recovery."""
from contextlib import ExitStack
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid

from src.button_buddy import config, operations

REQUEST = {"api_version": 1, "action": "config_set", "parameters": {"RESUME_DELAY": "5"}}
RESPONSE = {"api_version": 1, "ok": True, "result": {"message": "Saved."}}


def _worker(config_path, operation_id, pipe):
    config.CONFIG = Path(config_path)

    def apply():
        with (config.CONFIG.parent / "effect.txt").open("a") as output:
            output.write("applied\n")
            output.flush()
            os.fsync(output.fileno())
        pipe.send("applied")
        pipe.recv()
        return RESPONSE

    pipe.send(operations.execute(operation_id, REQUEST, apply))


class OperationTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(config, "CONFIG", self.home / "prefs/config"))
        self.operation_id = str(uuid.uuid4())
        self.directory = config.CONFIG.parent / "operations"
        self.database = self.directory / "ledger.sqlite3"

    def start_worker(self):
        context = multiprocessing.get_context("fork")
        parent, child = context.Pipe()
        process = context.Process(target=_worker, args=(str(config.CONFIG), self.operation_id, child))
        process.start()
        child.close()

        def cleanup():
            if process.is_alive():
                process.kill()
            process.join(timeout=5)
            parent.close()

        self.addCleanup(cleanup)
        self.assertTrue(parent.poll(5), "worker never entered its callback")
        self.assertEqual(parent.recv(), "applied")
        return process, parent

    def test_missing_query_and_invalid_input_create_no_files(self):
        self.assertIsNone(operations.query(self.operation_id))
        callback = Mock()
        for value in (None, "", "../operation", self.operation_id.upper(), self.operation_id.replace("-", "")):
            with self.subTest(value=value), self.assertRaises(operations.OperationError) as raised:
                operations.execute(value, REQUEST, callback)
            self.assertEqual(raised.exception.code, "invalid_operation_id")
        for request in ([], {"value": float("nan")}, {"value": object()}, {"value": "x" * operations.MAX_REQUEST_BYTES}):
            with self.subTest(request_type=type(request)), self.assertRaises(operations.OperationError) as raised:
                operations.execute(self.operation_id, request, callback)
            self.assertEqual(raised.exception.code, "invalid_operation_request")
        self.assertEqual(list(self.home.iterdir()), [])
        callback.assert_not_called()

    def test_running_is_durable_before_callback_and_complete_response_replays(self):
        def apply():
            observed = operations.query(self.operation_id)
            self.assertEqual(observed["state"], "running")
            self.assertNotIn("result", observed)
            with sqlite3.connect(self.database) as database:
                self.assertEqual(database.execute("SELECT state FROM operations").fetchone()[0], "running")
            return RESPONSE

        original = operations.execute(self.operation_id, REQUEST, apply)
        self.assertEqual(original["state"], "completed")
        self.assertEqual(original["result"], RESPONSE)
        retry = Mock(side_effect=AssertionError("must not run twice"))
        reordered = {"parameters": REQUEST["parameters"], "action": "config_set", "api_version": 1}
        self.assertEqual(operations.execute(self.operation_id, reordered, retry), original)
        self.assertEqual(operations.query(self.operation_id), original)
        original["result"]["result"]["message"] = "changed by caller"
        self.assertEqual(operations.query(self.operation_id)["result"], RESPONSE)
        retry.assert_not_called()
        self.assertEqual(self.directory.stat().st_mode & 0o777, 0o700)
        for path in self.directory.iterdir():
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_first_use_persists_all_parent_directory_links_before_action(self):
        real_sync = operations._sync_directory
        synced = []

        def sync(path):
            real_sync(path)
            synced.append(path)

        def apply():
            self.assertIn(config.CONFIG.parent, synced)
            self.assertIn(self.home, synced)
            self.assertIn(self.home.parent, synced)
            self.assertIn(self.directory, synced)
            return RESPONSE

        with patch.object(operations, "_sync_directory", side_effect=sync):
            self.assertEqual(operations.execute(self.operation_id, REQUEST, apply)["state"], "completed")

    def test_failed_api_envelope_is_completed_and_not_retried(self):
        response = {"api_version": 1, "ok": False, "error": {"code": "conflict", "message": "Reload settings."}}
        record = operations.execute(self.operation_id, REQUEST, lambda: response)
        retry = Mock()
        self.assertEqual(record["state"], "completed")
        self.assertEqual(operations.execute(self.operation_id, REQUEST, retry)["result"], response)
        retry.assert_not_called()

    def test_reusing_id_with_different_request_is_rejected_before_action(self):
        original = operations.execute(self.operation_id, REQUEST, lambda: RESPONSE)
        callback = Mock()
        with self.assertRaises(operations.OperationError) as raised:
            operations.execute(self.operation_id, {**REQUEST, "parameters": {"RESUME_DELAY": "6"}}, callback)
        self.assertEqual(raised.exception.code, "operation_conflict")
        self.assertEqual(operations.query(self.operation_id), original)
        callback.assert_not_called()

    def test_other_process_can_query_and_retry_a_live_operation(self):
        process, pipe = self.start_worker()
        self.assertEqual(operations.query(self.operation_id)["state"], "running")
        duplicate = Mock()
        self.assertEqual(operations.execute(self.operation_id, REQUEST, duplicate)["state"], "running")
        duplicate.assert_not_called()
        pipe.send("finish")
        self.assertTrue(pipe.poll(5), "worker did not commit its result")
        completed = pipe.recv()
        process.join(timeout=5)
        self.assertEqual(process.exitcode, 0)
        self.assertEqual(operations.query(self.operation_id), completed)
        self.assertEqual((config.CONFIG.parent / "effect.txt").read_text(), "applied\n")

    def test_killed_process_becomes_unknown_and_never_reexecutes_effect(self):
        process, _pipe = self.start_worker()
        process.kill()
        process.join(timeout=5)
        self.assertFalse(process.is_alive())
        record = operations.query(self.operation_id)
        self.assertEqual(record["state"], "outcome_unknown")
        self.assertNotIn("result", record)
        duplicate = Mock()
        self.assertEqual(operations.execute(self.operation_id, REQUEST, duplicate), record)
        duplicate.assert_not_called()
        self.assertEqual((config.CONFIG.parent / "effect.txt").read_text(), "applied\n")

    def test_callback_exception_does_not_persist_or_return_exception_text(self):
        secret = "private exception text must never be saved"
        record = operations.execute(self.operation_id, REQUEST, Mock(side_effect=RuntimeError(secret)))
        self.assertEqual(record["state"], "outcome_unknown")
        self.assertEqual(record["error"], operations.UNKNOWN)
        self.assertNotIn(secret, json.dumps(record))
        self.assertNotIn(secret.encode(), self.database.read_bytes())
        retry = Mock()
        self.assertEqual(operations.execute(self.operation_id, REQUEST, retry), record)
        retry.assert_not_called()

    def test_invalid_or_oversized_response_keeps_an_unknown_receipt(self):
        for result in (None, {"value": float("inf")}, {"value": "x" * operations.MAX_RESULT_BYTES}):
            with self.subTest(result_type=type(result)):
                operation_id = str(uuid.uuid4())
                record = operations.execute(operation_id, REQUEST, lambda: result)
                self.assertEqual(record["state"], "outcome_unknown")
                self.assertEqual(operations.query(operation_id), record)

    def test_capacity_never_evicts_an_old_id_or_runs_a_new_action(self):
        original = operations.execute(self.operation_id, REQUEST, lambda: RESPONSE)
        callback = Mock()
        for limits in ({"MAX_RECORDS": 1}, {"MAX_RESERVED_BYTES": operations.MAX_RESULT_BYTES}):
            with self.subTest(limits=limits), patch.multiple(operations, **limits):
                with self.assertRaises(operations.OperationError) as raised:
                    operations.execute(str(uuid.uuid4()), REQUEST, callback)
                self.assertEqual(raised.exception.code, "operation_store_full")
                self.assertEqual(operations.execute(self.operation_id, REQUEST, callback), original)
        callback.assert_not_called()
        self.assertEqual(operations.query(self.operation_id), original)

    def test_durability_failure_before_callback_cannot_apply_changes(self):
        callback = Mock()
        real_sync = operations._sync_directory
        def fail_receipt_sync(path):
            if path == self.directory:
                with sqlite3.connect(self.database) as database:
                    if database.execute("SELECT COUNT(*) FROM operations").fetchone()[0]:
                        raise OSError("simulated failed directory sync")
            return real_sync(path)

        with patch.object(operations, "_sync_directory", side_effect=fail_receipt_sync):
            with self.assertRaises(operations.OperationError) as raised:
                operations.execute(self.operation_id, REQUEST, callback)
        self.assertEqual(raised.exception.code, "operation_store_unavailable")
        callback.assert_not_called()
        self.assertEqual(operations.query(self.operation_id)["state"], "outcome_unknown")

    def test_failed_result_commit_is_reconciled_without_repeating_callback(self):
        callback = Mock(return_value=RESPONSE)
        with patch.object(operations, "_complete", side_effect=sqlite3.OperationalError("simulated disk full")):
            with self.assertRaises(operations.OperationError):
                operations.execute(self.operation_id, REQUEST, callback)
        callback.assert_called_once()
        self.assertEqual(operations.query(self.operation_id)["state"], "outcome_unknown")
        self.assertEqual(operations.execute(self.operation_id, REQUEST, callback)["state"], "outcome_unknown")
        callback.assert_called_once()

    def test_shared_directory_and_symlinks_are_not_adopted(self):
        self.directory.mkdir(parents=True, mode=0o755)
        callback = Mock()
        with self.assertRaises(operations.OperationError):
            operations.execute(self.operation_id, REQUEST, callback)
        self.directory.chmod(0o700)
        outside = self.home / "outside"
        outside.write_text("keep unchanged")
        self.database.symlink_to(outside)
        with self.assertRaises(operations.OperationError):
            operations.execute(self.operation_id, REQUEST, callback)
        self.assertEqual(outside.read_text(), "keep unchanged")
        callback.assert_not_called()

    def test_future_or_corrupt_ledger_stops_before_callback(self):
        operations.execute(self.operation_id, REQUEST, lambda: RESPONSE)
        callback = Mock()
        with sqlite3.connect(self.database) as database:
            database.execute("PRAGMA user_version=2")
        with self.assertRaises(operations.OperationError):
            operations.execute(str(uuid.uuid4()), REQUEST, callback)
        self.database.write_bytes(b"invalid ledger")
        with self.assertRaises(operations.OperationError):
            operations.execute(str(uuid.uuid4()), REQUEST, callback)
        callback.assert_not_called()

    def test_lost_database_or_record_does_not_make_an_old_id_executable(self):
        operations.execute(self.operation_id, REQUEST, lambda: RESPONSE)
        callback = Mock()
        with sqlite3.connect(self.database) as database:
            database.execute("DELETE FROM operations")
        with self.assertRaises(operations.OperationError):
            operations.execute(self.operation_id, REQUEST, callback)
        self.database.unlink()
        with self.assertRaises(operations.OperationError):
            operations.execute(self.operation_id, REQUEST, callback)
        with self.assertRaises(operations.OperationError):
            operations.query(self.operation_id)
        callback.assert_not_called()
