# Rediscover admitted requests across browser origins

## Problem

Browser local storage is scoped to the localhost port. Restarting the service
on another port or opening another browser lost its pending UUID list, even
though execution receipts still existed. A crash before execution began also
left no durable record that an HTTP request had already been accepted.

## Decision

Add a bounded browser admission table to the existing private version-1 store.
Persist UUID, canonical request fingerprint, action and creation time before
the service accepts a mutation. Never store an executable job or its parameters.
Return false for duplicate admissions so the service can query their state
without automatically requeueing them after a crash.

Expose paginated unacknowledged summaries and separate idempotent acknowledgement
bookkeeping. Reconcile real execution ownership through existing locks, preserve
complete receipts, and require an explicit review of unknown/not-found outcomes.
A local UUID whose request never reached the service can be acknowledged without
creating storage. Acknowledgement has no receipt or admission of its own.

Reserve execution capacity for unstarted intents. The existing execute path
accounts for these reservations and rejects an acknowledged unstarted UUID,
preventing delayed execution from hiding behind an acknowledgement race.

## Affected paths

`src/button_buddy/operations.py` adds `browser_admit`, `browser_list`,
`browser_ack`, additive table handling and shared capacity/fingerprint checks.
`src/button_buddy/browser_api.py` exports separate `BOOKKEEPING_ACTIONS` and
provides strict `operation_list`/`operation_ack` envelopes. New browser-operation
tests and extended adapter tests cover process and storage interactions.
The browser API and operation-record development contracts document integration.

## Constraints

Keep `PRAGMA user_version=1`, the operations table and its state constraint,
existing UUIDs and complete response envelopes unchanged. Older version-1
readers ignore the additive browser table. Private file/lock checks and bounded
SQLite storage remain mandatory. No automatic replay, silent eviction, job
payload persistence, arbitrary SQL, or extra receipt for acknowledgement.

The service must hold its queue condition across admission and insertion and
reject acknowledgement of locally queued/running requests. Ledger registry
serialization covers actual execution/acknowledgement races. A not-found
summary remains a request to inspect current state, not proof of an effect or
permission to retry. The existing durable-operation context note and current
receipt implementation informed these semantics.

## Verification

The focused browser adapter, operations, API, profiles, configuration, setup,
wake, Bluetooth and verification suite passed 236 tests. This includes 19 new
browser-operation tests and 3 additional API tests. Real separate processes
exercise simultaneous admission, service death after admission, a live callback,
SIGKILL after an effect, and acknowledgement before delayed execution. Tests
also cover schema compatibility, bounded pagination, capacity reservations,
failed admission sync, preservation of saved results and private field omission.

`python3 -m py_compile src/button_buddy/browser_api.py
src/button_buddy/operations.py` and `git diff --check` passed. Hardware and desktop
authorization were not exercised. This is development reliability work, so no
release infographic is appropriate.
