"""Durable, opt-in mutation receipts without replaying uncertain operations.

The caller supplies an operation UUID, a canonical request without transport
IDs, and a callback returning its complete JSON response. This is a receipt
ledger, not a scheduler or an exactly-once guarantee for external effects.
"""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import time
import uuid

from . import config

SCHEMA_VERSION = 1
MAX_RECORDS = 4096
MAX_REQUEST_BYTES = 65536
MAX_RESULT_BYTES = 131072
MAX_RESERVED_BYTES = 16 * 1024 * 1024
MAX_DATABASE_PAGES = 8192  # 32 MiB, plus a transient SQLite rollback journal.
LOCK_TIMEOUT = 5
UNKNOWN = {"code": "operation_outcome_unknown",
           "message": "The operation ended without a durable result. Check the current setup before starting a new operation."}


class OperationError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _unavailable():
    return OperationError("operation_store_unavailable",
                          "Operation history is unavailable. No automatic retry was attempted; check the operation status and current setup.")


def _identifier(value):
    try:
        if not isinstance(value, str) or str(uuid.UUID(value)) != value:
            raise ValueError
    except (ValueError, AttributeError):
        raise OperationError("invalid_operation_id", "Use a canonical UUID for the operation ID.") from None
    return value


def _json(value, limit):
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    if len(encoded.encode("utf-8")) > limit:
        raise ValueError("Operation object exceeds its storage limit.")
    return encoded


def _directory(create):
    path = config.CONFIG.parent / "operations"
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise _unavailable()
    if not os.path.lexists(path / "ledger.sqlite3"):
        if any(name.name != "registry.lock" for name in path.glob("*.lock")):
            raise _unavailable()
        if create:
            # First use may also create the configuration directory and its
            # parents. Persist each containing link before creating a receipt;
            # syncing the operations directory alone cannot protect those links.
            for parent in path.parents:
                _sync_directory(parent)
    return path


def _open_private(path, create=False):
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC
    if create:
        flags |= os.O_CREAT
    fd = os.open(path, flags, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise _unavailable()
        return fd
    except BaseException:
        os.close(fd)
        raise


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _lock(fd, wait=False):
    deadline = time.monotonic() + LOCK_TIMEOUT
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            if not wait:
                return False
            if time.monotonic() >= deadline:
                raise OperationError("operation_store_busy", "Operation history is busy. Query this operation again shortly.")
            time.sleep(0.01)


@contextmanager
def _store(create=False):
    """Serialize short database changes; never hold this lock for the action."""
    registry = None
    database = None
    try:
        path = _directory(create)
        if path is None:
            yield None, None
            return
        dbpath = path / "ledger.sqlite3"
        if not create and not os.path.lexists(dbpath):
            yield path, None
            return
        registry = _open_private(path / "registry.lock", create=create)
        _lock(registry, wait=True)
        fd = _open_private(dbpath, create=create)
        os.close(fd)
        # A private directory prevents other users replacing SQLite sidecars.
        # Reject preexisting links or shared files before SQLite opens them.
        for suffix in ("-journal", "-wal", "-shm"):
            sidecar = Path(str(dbpath) + suffix)
            if os.path.lexists(sidecar):
                fd = _open_private(sidecar)
                os.close(fd)
        database = sqlite3.connect(str(dbpath), timeout=1, isolation_level=None)
        database.row_factory = sqlite3.Row
        version = database.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, SCHEMA_VERSION):
            raise _unavailable()
        if version == 0:
            if (not create or database.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone()
                    or any(name.name != "registry.lock" for name in path.glob("*.lock"))):
                raise _unavailable()
            database.execute("PRAGMA page_size=4096")
        if database.execute("PRAGMA page_size").fetchone()[0] != 4096:
            raise _unavailable()
        database.execute("PRAGMA journal_mode=DELETE")
        database.execute("PRAGMA synchronous=FULL")
        database.execute(f"PRAGMA max_page_count={MAX_DATABASE_PAGES}")
        if version == 0:
            database.execute("BEGIN IMMEDIATE")
            database.execute("""CREATE TABLE operations (
                operation_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('running','completed','outcome_unknown')),
                created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
                result TEXT, reserved_bytes INTEGER NOT NULL CHECK(reserved_bytes >= 0))""")
            database.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            database.commit()
            _sync_directory(path)
        yield path, database
    except (OSError, sqlite3.Error) as exc:
        raise _unavailable() from exc
    finally:
        if database is not None:
            database.close()
        if registry is not None:
            os.close(registry)


def _lookup(database, operation_id):
    return database.execute("SELECT * FROM operations WHERE operation_id=?", (operation_id,)).fetchone()


def _record(row):
    record = {key: row[key] for key in ("operation_id", "state", "created_at", "updated_at")}
    if row["state"] == "completed":
        try:
            result = json.loads(row["result"])
            _json(result, MAX_RESULT_BYTES)
        except (TypeError, ValueError, OverflowError, RecursionError):
            raise _unavailable() from None
        record["result"] = result
    elif row["state"] == "outcome_unknown":
        record["error"] = dict(UNKNOWN)
    return record


def _complete(database, operation_id, state, result=None):
    database.execute("BEGIN IMMEDIATE")
    changed = database.execute("UPDATE operations SET state=?, updated_at=?, result=?, reserved_bytes=? WHERE operation_id=?",
                               (state, int(time.time()), result, len(result.encode("utf-8")) if result else 0, operation_id))
    if changed.rowcount != 1:
        raise _unavailable()
    database.commit()
    return _record(_lookup(database, operation_id))


def _existing(path, database, row):
    if row["state"] != "running":
        return _record(row)
    fd = None
    try:
        try:
            fd = _open_private(path / (row["operation_id"] + ".lock"))
        except FileNotFoundError:
            # Losing the ownership file makes the result uncertain, never
            # permission to execute the operation again.
            return _complete(database, row["operation_id"], "outcome_unknown")
        if _lock(fd):
            return _complete(database, row["operation_id"], "outcome_unknown")
        return _record(row)
    finally:
        if fd is not None:
            os.close(fd)


def query(operation_id):
    """Read a receipt, or safely reconcile an interrupted owner; absent is None."""
    operation_id = _identifier(operation_id)
    with _store() as (path, database):
        if database is None:
            return None
        row = _lookup(database, operation_id)
        return _existing(path, database, row) if row else None


def execute(operation_id, request, callback):
    """Run a new operation once, or return its existing receipt without replay.

    The running receipt commits before callback begins. The per-operation
    flock stays held until a terminal receipt commits, so another process can
    query or retry without mistaking a live operation for an interrupted one.
    Completed API error envelopes are results too; they must not be retried
    under the same ID after conditions or preferences change.
    """
    operation_id = _identifier(operation_id)
    try:
        fingerprint = hashlib.sha256(_json(request, MAX_REQUEST_BYTES).encode("utf-8")).hexdigest()
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise OperationError("invalid_operation_request", "Provide a bounded JSON request for the operation.") from None
    owned = None
    try:
        with _store(create=True) as (path, database):
            row = _lookup(database, operation_id)
            if row:
                if row["fingerprint"] != fingerprint:
                    raise OperationError("operation_conflict", "This operation ID belongs to a different request. Use a new ID for a deliberate new action.")
                return _existing(path, database, row)
            if os.path.lexists(path / (operation_id + ".lock")):
                # A partial first write or lost database record cannot prove
                # this UUID is new. Never reuse its old ownership file.
                raise _unavailable()
            count, reserved = database.execute("SELECT COUNT(*), COALESCE(SUM(reserved_bytes),0) FROM operations").fetchone()
            lock_count = sum(1 for name in path.glob("*.lock") if name.name != "registry.lock")
            if (count >= MAX_RECORDS or lock_count >= MAX_RECORDS
                    or reserved + MAX_RESULT_BYTES > MAX_RESERVED_BYTES):
                raise OperationError("operation_store_full", "Operation history has reached its storage limit. Existing receipts remain available; no action was started.")
            owned = _open_private(path / (operation_id + ".lock"), create=True)
            if not _lock(owned):
                raise OperationError("operation_store_busy", "This operation's ownership could not be verified. Query it again shortly.")
            now = int(time.time())
            database.execute("BEGIN IMMEDIATE")
            database.execute("INSERT INTO operations VALUES(?,?,?,?,?,?,?)",
                             (operation_id, fingerprint, "running", now, now, None, MAX_RESULT_BYTES))
            database.commit()
            _sync_directory(path)
        try:
            result = _json(callback(), MAX_RESULT_BYTES)
        except BaseException as exc:
            with _store() as (_path, database):
                if database is None:
                    raise _unavailable()
                record = _complete(database, operation_id, "outcome_unknown")
            if not isinstance(exc, Exception):
                raise
            return record
        with _store() as (_path, database):
            if database is None:
                raise _unavailable()
            return _complete(database, operation_id, "completed", result)
    finally:
        if owned is not None:
            os.close(owned)
