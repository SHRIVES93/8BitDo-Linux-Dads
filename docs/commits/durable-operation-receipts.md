# Durable operation receipts

## Problem

The versioned local API serialized settings changes but had no durable receipt
for a mutation whose client disconnected or whose process stopped after making
an external change. Repeating such a request could repeat an effect, and a
short-lived service process could not report whether an earlier request was
still running, completed or uncertain.

## Decision

Add an opt-in operations module with canonical UUIDs and request fingerprints.
Commit a running receipt before calling the action, hold a per-operation flock
through terminal commit, and return the stored complete API envelope for
duplicates. A live owner stays queryable without holding the short registry
lock. An abandoned running receipt becomes outcome_unknown and never executes
again. Unexpected exceptions and invalid results use fixed recovery messages;
arbitrary exception text and original request bodies are not persisted.

Use private SQLite storage with full synchronous commits and explicit directory
sync, including every containing link on first use. Bound records, reserved
payload and database size without silently evicting old IDs. Refuse corrupted,
future-version, insecure or lost stores rather than rebuilding their history.

## Affected paths

src/button_buddy/operations.py introduces OperationError, execute and query.
tests/test_operations.py exercises real process ownership and SIGKILL recovery,
duplicate/conflicting requests, failed API responses, storage and result failures,
capacity, permissions and parent-directory durability. The new development
guide documents the adapter interface, storage, limits and recovery semantics.
The companion API wires this optional core module in a separate change.

## Constraints

Preserve existing callers that do not opt into receipts. The API must check
caller identity and authorization before opening or reading the ledger and
must provide a canonical request without transport or operation IDs. Preserve
existing validation-failure envelopes as completed results. Do not schedule
jobs, automatically retry unknown outcomes, infer hardware success, silently
discard history or claim exactly-once external effects. Reset/archive handling
is deliberately absent; deleting history removes its retry guarantees.

## Verification

python3 -B -m unittest tests.test_operations -q passed 15 tests, including actual
separate-process locking, duplicate calls and a SIGKILL after a simulated durable
side effect. python3 -B -m unittest tests.test_operations tests.test_reconnect
tests.test_guide_button tests.test_startup tests.test_quicksetup
tests.test_devices_gui tests.test_staging -q passed 119 tests with no skips.
git diff --check passed. Storage failures and directory-sync failure are injected;
no physical power-loss, systemd, controller, display or HDMI audio tests were run.
Durability depends on a local filesystem and storage honoring sync operations.
