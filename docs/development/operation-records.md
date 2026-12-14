# Durable operation receipts

The optional local operation ledger gives a caller a stable receipt when a
mutation takes longer than its connection, or the response is lost. It stores
the running state before the action starts and the complete API response
before reporting completion. Repeating the same operation UUID and request
returns that receipt. It does not start the action again.

The ledger does not make systemd, display changes, settings and the filesystem
one atomic transaction. A process can stop after an external effect and before
its result is saved. That operation becomes `outcome_unknown`; the caller must
inspect the current setup before deliberately issuing a new operation ID.
There is no automatic retry of an unknown result and no exactly-once claim.

## Core interface

`button_buddy.operations` exposes execution receipts and browser admission:

| Function | Behavior |
| --- | --- |
| `execute(operation_id, request, callback)` | Record a new operation, run its synchronous callback, and save its complete JSON response; return an existing receipt for a duplicate. |
| `query(operation_id)` | Return a receipt, or `None` if it is absent. A query does not create a missing store. A running receipt whose owner has exited is reconciled to `outcome_unknown`. |
| `browser_admit(operation_id, request)` | Durably record an intent before accepting a browser mutation. Return true only for a new intent without an existing execution receipt; false means query the existing request instead of queueing it again. |
| `browser_list(limit=100, cursor=None)` | Return a bounded page of unacknowledged browser summaries as `{operations,next_cursor}`. No request parameters or result bodies are listed. |
| `browser_ack(operation_id)` | Idempotently acknowledge an inspected terminal/unstarted browser intent, preserving its original receipt. Running receipts refuse. A never-admitted local UUID succeeds without creating storage. |

An operation ID is a canonical lowercase UUID string. The request is a JSON
object containing the validated protocol version, action and parameters.
Remove transport request IDs and the operation ID before passing that request
to the ledger. Sorted, compact JSON is hashed to identify the request; the
request body is not saved. Reusing an ID with a different request raises
`OperationError` with code `operation_conflict`.

Perform the normal caller-identity and authorization checks before opening the
ledger, including for queries and duplicate requests. The ledger is not an
authorization boundary. An adapter should retain the existing request format
for callers that do not opt into operation receipts. It should supply its
complete response envelope from the callback, including an `ok: false`
envelope for validation or other expected failures. Those failures are
completed responses and remain stable on duplicate delivery.

A receipt contains `operation_id`, `state`, `created_at` and `updated_at`.
Timestamps are Unix seconds. A `completed` receipt also contains the saved
callback envelope as `result`. An `outcome_unknown` receipt contains a fixed
`error` with recovery guidance. A `running` receipt has neither field. The
adapter may expose this metadata alongside its usual response; it should not
report a running or unknown receipt as a successful completed action.

Unexpected callback exceptions and invalid or oversized callback responses
produce `outcome_unknown`. Arbitrary exception text is not returned or saved.
`KeyboardInterrupt` and `SystemExit` are recorded when possible and then
propagated. A storage failure before the running receipt commits prevents the
callback. Failure to save the final result leaves a receipt that can later be
reconciled to unknown.

## Browser admission and discovery

Browser storage is scoped to an origin, including its port. The local service
can restart on another loopback port, and users can open another browser. The
`browser_requests` table therefore persists admitted UUIDs independently of the
browser's local pending list. It stores only UUID, canonical fingerprint, bounded
action name, creation time and acknowledgement flag. It contains no executable
request body, hardware identity, controller label or job scheduler.

The HTTP service holds its queue condition while admitting a new request and
inserting it into its in-memory queue, and responds 202 only after admission is
durable. It never queues an existing admission automatically. A crash between
admission and execution leaves a discoverable `not_found` summary. The caller
must inspect current state before acknowledging it and deliberately creating a
new operation UUID. An admission's absence of a receipt is not replay authority.

Discovery lists unacknowledged admissions in insertion order, including recent
completed operations that have not been acknowledged. Existing execution rows
are reconciled through the same ownership locks as `query`; otherwise the state
is `not_found`. The service overlays its known local queue state. Summaries have
`operation_id`, `action`, `state`, `created_at`, and `updated_at` when a receipt
exists. Pages contain 1–200 entries (default 100). Pass the opaque `next_cursor`
back unchanged; it checks both a stable row position and its UUID, so concurrent
acknowledgements do not skip older pending requests. No client SQL is accepted.

The authenticated `operation_ack` API requires explicit confirmation but has no
operation UUID, admission or receipt of its own. Automatically acknowledge only
after reading a matching complete execution response. Unknown/not-found results
need an explicit review of current state. Under its queue condition the service
rejects acknowledgement of a locally queued/running request. The registry lock
then resolves races with execution: an existing running receipt refuses, while
acknowledging an unstarted admission prevents any delayed `execute` from starting
it. Repeating acknowledgement is safe and never deletes or rewrites the original
execution response. Acknowledged IDs remain recognized rather than reusable.

The extra table is additive to schema version 1. The existing operations table,
its state constraint and saved envelopes are unchanged. Older version-1 clients
can still read existing receipts and ignore this table; newer callers enforce
the additional admission reservation and acknowledged-intent checks.

## Storage and ownership

The store lives in `operations/` beside the existing `resume-display/config`
file. Its directory is private to the current user (`0700`); the SQLite
database and lock files are private regular files (`0600`). Links, files owned
by another user and group/world-accessible files are rejected. The database
has an independent version 1 schema; unknown versions and corrupted stores
stop execution instead of being replaced.

SQLite uses full synchronous commits and its rollback journal. First use
syncs every containing directory link before creating the ledger, including
new configuration parents. Schema and running-receipt creation also sync the
operations directory before the callback can begin.

A short registry lock protects database changes. Each operation has a separate
`flock` held from the running commit until its terminal result commits. The
callback runs outside the registry lock, allowing other processes to query a
long-running action or return its duplicate receipt. Ownership comes from the
live lock, not a saved process ID that could be reused. An absent lock or an
unowned running receipt becomes unknown. Lost database files or records with
remaining operation lock files are not treated as fresh executable requests.

## Capacity and recovery limits

The initial bounds are 4,096 operations, 64 KiB for the canonical request and
128 KiB for each saved result. A running operation reserves its maximum result
size; combined reservations and completed result payloads are capped at
16 MiB. The database itself has a 32 MiB page limit, plus its temporary rollback
journal and bounded lock files. Existing receipts remain queryable when a
capacity limit is reached. New actions fail before their callback.

Browser admissions have the same 4,096 retained-ID bound. Unacknowledged intents
without an execution row reserve one execution slot and one maximum result
payload each. Other current-version callers cannot consume those reservations;
the admitted operation discounts its own reservation as it begins. Acknowledging
an unstarted intent releases that unused reservation, but does not remove its
admission or make its UUID executable. Completed/unknown receipt space is never
silently reclaimed. Bookkeeping acknowledgements do not consume new receipt
slots, preventing recursive recovery records or artificial history exhaustion.

Receipts are never silently evicted. Evicting an old UUID would make a delayed
retry look new and allow it to run again. There is no reset or archive API in
this implementation. Removing or replacing the whole store loses its retry
protection; any future explicit archival/reset workflow must require fresh
operation IDs and explain that older receipts are unavailable. SQLite durability
also depends on the local filesystem and storage honoring sync operations.

The ledger does not start a daemon, queue background work or infer whether an
unknown hardware effect succeeded. Hardware validation and current-state checks
remain the responsibility of the action and its caller.
