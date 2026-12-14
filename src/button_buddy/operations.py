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
import re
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
MAX_BROWSER_PAGE = 200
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


def _fingerprint(request):
    try:
        return hashlib.sha256(_json(request, MAX_REQUEST_BYTES).encode("utf-8")).hexdigest()
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise OperationError("invalid_operation_request", "Provide a bounded JSON request for the operation.") from None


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


def _browser_table(database, create=False):
    """An additive table leaves existing version-1 readers and receipts intact."""
    exists = database.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='browser_requests'").fetchone()
    if not exists and create:
        database.execute("""CREATE TABLE browser_requests (
            operation_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
            action TEXT NOT NULL, created_at INTEGER NOT NULL,
            acknowledged INTEGER NOT NULL DEFAULT 0 CHECK(acknowledged IN (0,1)))""")
        return True
    return bool(exists)


def _browser_lookup(database, operation_id):
    if not _browser_table(database):
        return None
    return database.execute("SELECT rowid AS position, * FROM browser_requests WHERE operation_id=?",
                            (operation_id,)).fetchone()


def _browser_reservations(database, exclude=None):
    if not _browser_table(database):
        return 0
    return database.execute("""SELECT COUNT(*) FROM browser_requests AS b
        LEFT JOIN operations AS o ON o.operation_id=b.operation_id
        WHERE b.acknowledged=0 AND o.operation_id IS NULL AND b.operation_id != ?""",
                            (exclude or "",)).fetchone()[0]


def _capacity(path, database, operation_id):
    count, reserved = database.execute("SELECT COUNT(*), COALESCE(SUM(reserved_bytes),0) FROM operations").fetchone()
    pending = _browser_reservations(database, exclude=operation_id)
    lock_count = sum(1 for name in path.glob("*.lock") if name.name != "registry.lock")
    if (count + pending >= MAX_RECORDS or lock_count + pending >= MAX_RECORDS
            or reserved + (pending + 1) * MAX_RESULT_BYTES > MAX_RESERVED_BYTES):
        raise OperationError("operation_store_full", "Operation history has reached its storage limit. Existing receipts remain available; no action was started.")


def browser_admit(operation_id, request):
    """Durably remember a browser intent before HTTP acceptance, never its job.

    Return True only for a new intent with no existing receipt. An existing
    admission/receipt returns False, even when it was never started, so a new
    service must query the outcome instead of automatically queueing it again.
    The service holds its queue condition across admission and queue insertion.
    """
    operation_id = _identifier(operation_id)
    if (not isinstance(request, dict) or set(request) != {"api_version", "action", "parameters"}
            or type(request["api_version"]) is not int or request["api_version"] != 1
            or not isinstance(request["action"], str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,79}", request["action"])
            or request["action"] == "operation_ack" or not isinstance(request["parameters"], dict)
            or "operation_id" in request["parameters"]):
        raise OperationError("invalid_operation_request", "Admit one canonical browser mutation without transport IDs.")
    fingerprint = _fingerprint(request)
    with _store(create=True) as (path, database):
        _browser_table(database, create=True)
        admission = _browser_lookup(database, operation_id)
        receipt = _lookup(database, operation_id)
        if any(row and row["fingerprint"] != fingerprint for row in (admission, receipt)):
            raise OperationError("operation_conflict", "This operation ID belongs to a different request. Use a new ID for a deliberate new action.")
        if admission:
            return False
        if database.execute("SELECT COUNT(*) FROM browser_requests").fetchone()[0] >= MAX_RECORDS:
            raise OperationError("operation_store_full", "Browser request history has reached its storage limit. Existing requests remain available; no action was admitted.")
        if receipt is None:
            if os.path.lexists(path / (operation_id + ".lock")):
                raise _unavailable()
            _capacity(path, database, operation_id)
        now = receipt["created_at"] if receipt else int(time.time())
        database.execute("BEGIN IMMEDIATE")
        database.execute("INSERT INTO browser_requests VALUES(?,?,?,?,0)",
                         (operation_id, fingerprint, request["action"], now))
        database.commit()
        _sync_directory(path)
        return receipt is None


def _browser_cursor(database, cursor):
    if cursor is None:
        return 0
    if not isinstance(cursor, str) or len(cursor) > 56:
        raise OperationError("invalid_operation_cursor", "Restart the browser request history check.")
    number, separator, operation_id = cursor.partition(":")
    if (not separator or not number.isascii() or not number.isdigit()
            or number.startswith("0") or len(number) > 19):
        raise OperationError("invalid_operation_cursor", "Restart the browser request history check.")
    position = int(number)
    if position > 9223372036854775807:
        raise OperationError("invalid_operation_cursor", "Restart the browser request history check.")
    try:
        _identifier(operation_id)
    except OperationError:
        raise OperationError("invalid_operation_cursor", "Restart the browser request history check.") from None
    row = database.execute("SELECT operation_id FROM browser_requests WHERE rowid=?", (position,)).fetchone()
    if not row or row[0] != operation_id:
        raise OperationError("invalid_operation_cursor", "Restart the browser request history check.")
    return position


def browser_list(*, limit=100, cursor=None):
    """List unacknowledged intents across browser origins without replay data."""
    if type(limit) is not int or not 1 <= limit <= MAX_BROWSER_PAGE:
        raise OperationError("invalid_operation_page", "Choose 1 through 200 requests per page.")
    with _store() as (path, database):
        if database is None or not _browser_table(database):
            if cursor is not None:
                raise OperationError("invalid_operation_cursor", "Restart the browser request history check.")
            return {"operations": [], "next_cursor": None}
        after = _browser_cursor(database, cursor)
        rows = database.execute("""SELECT rowid AS position, * FROM browser_requests
            WHERE acknowledged=0 AND rowid>? ORDER BY rowid LIMIT ?""", (after, limit + 1)).fetchall()
        result = []
        for row in rows[:limit]:
            receipt = _lookup(database, row["operation_id"])
            record = _existing(path, database, receipt) if receipt else None
            summary = {"operation_id": row["operation_id"], "action": row["action"],
                       "state": record["state"] if record else "not_found", "created_at": row["created_at"]}
            if record:
                summary["updated_at"] = record["updated_at"]
            result.append(summary)
        last = rows[limit - 1] if len(rows) > limit else None
        return {"operations": result, "next_cursor": f"{last['position']}:{last['operation_id']}" if last else None}


def browser_ack(operation_id):
    """Acknowledge inspected intent; never delete or rewrite its durable result.

    This idempotent bookkeeping has no separate admission/receipt. The service
    first rejects its currently queued/running UUID under the queue condition.
    Registry serialization also prevents acknowledgement racing an executing
    callback: a running receipt refuses, or acknowledgement prevents a delayed
    execute from starting an admitted request that has no receipt yet.
    """
    operation_id = _identifier(operation_id)
    with _store() as (path, database):
        record = None
        if database is not None:
            receipt = _lookup(database, operation_id)
            record = _existing(path, database, receipt) if receipt else None
            if record and record["state"] == "running":
                raise OperationError("operation_running", "Wait for this request to finish before acknowledging it.")
            admission = _browser_lookup(database, operation_id)
            if admission and not admission["acknowledged"]:
                database.execute("BEGIN IMMEDIATE")
                database.execute("UPDATE browser_requests SET acknowledged=1 WHERE operation_id=?", (operation_id,))
                database.commit()
                _sync_directory(path)
        # A browser may have saved its UUID before the request ever reached
        # admission. An explicit review can clear that local-only pending ID.
        return {"operation_id": operation_id, "acknowledged": True,
                "state": record["state"] if record else "not_found"}


def execute(operation_id, request, callback):
    """Run a new operation once, or return its existing receipt without replay.

    The running receipt commits before callback begins. The per-operation
    flock stays held until a terminal receipt commits, so another process can
    query or retry without mistaking a live operation for an interrupted one.
    Completed API error envelopes are results too; they must not be retried
    under the same ID after conditions or preferences change.
    """
    operation_id = _identifier(operation_id)
    fingerprint = _fingerprint(request)
    owned = None
    try:
        with _store(create=True) as (path, database):
            row = _lookup(database, operation_id)
            if row:
                if row["fingerprint"] != fingerprint:
                    raise OperationError("operation_conflict", "This operation ID belongs to a different request. Use a new ID for a deliberate new action.")
                return _existing(path, database, row)
            admission = _browser_lookup(database, operation_id)
            if admission:
                if admission["fingerprint"] != fingerprint:
                    raise OperationError("operation_conflict", "This operation ID belongs to a different request. Use a new ID for a deliberate new action.")
                if admission["acknowledged"]:
                    raise OperationError("operation_acknowledged", "This unstarted browser request was acknowledged. Review the current setup and use a new ID for a deliberate new action.")
            if os.path.lexists(path / (operation_id + ".lock")):
                # A partial first write or lost database record cannot prove
                # this UUID is new. Never reuse its old ownership file.
                raise _unavailable()
            _capacity(path, database, operation_id)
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
