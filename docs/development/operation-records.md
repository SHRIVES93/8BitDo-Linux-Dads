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

`button_buddy.operations` has two entry points:

| Function | Behavior |
| --- | --- |
| `execute(operation_id, request, callback)` | Record a new operation, run its synchronous callback, and save its complete JSON response; return an existing receipt for a duplicate. |
| `query(operation_id)` | Return a receipt, or `None` if it is absent. A query does not create a missing store. A running receipt whose owner has exited is reconciled to `outcome_unknown`. |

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

Receipts are never silently evicted. Evicting an old UUID would make a delayed
retry look new and allow it to run again. There is no reset or archive API in
this implementation. Removing or replacing the whole store loses its retry
protection; any future explicit archival/reset workflow must require fresh
operation IDs and explain that older receipts are unavailable. SQLite durability
also depends on the local filesystem and storage honoring sync operations.

The ledger does not start a daemon, queue background work or infer whether an
unknown hardware effect succeeded. Hardware validation and current-state checks
remain the responsibility of the action and its caller.
