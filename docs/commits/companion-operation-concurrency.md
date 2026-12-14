# Companion operation concurrency

## Problem

Every companion panel used one shared browser-storage key for its pending UUID.
Two panels could overwrite that pointer and an earlier completion could remove
the later request's ID. The bridge also held its request lock during read-only
status and receipt queries, delaying recovery reads until the active mutation
completed or timed out.

## Decision

Store each UUID in a separate entry, enumerate entries when recovering and
remove only the matching completed request's entry. Preserve older single-key
pointers by copying them to the new form before recovery. Retain a pending ID
unless its own valid receipt is available, validate completed API envelopes and
display a stored failure's original message. Invalid persisted IDs require
explicit review but cannot leave the panel permanently blocked.

Keep mutations serialized in the bridge while allowing status and
operation_status calls to execute concurrently. These requests use the same
identity checks, environment construction, bounds and subprocess cleanup.

## Affected paths

plugins/decky/src/client.ts changes browser-storage ownership and recovery.
protocol.ts validates operation receipt identity, states and saved envelopes.
plugins/decky/main.py splits the read path from the mutation lock. Client and
bridge regression tests exercise interleaved panels and live receipt queries.
docs/development/companion-api.md describes these concurrency rules.

## Constraints

Never replay a failed or interrupted mutation, clear another operation's ID,
accept an unrelated receipt, bypass the normal-user boundary or tie controller
services to panel lifetime. Preserve API 1 clients without receipt capabilities,
the optional browser-storage fallback and existing process timeout/cleanup.

## Verification

npm test in plugins/decky passed 20 tests; npm run typecheck passed.
python3 -B -m unittest tests.test_decky_bridge -q passed 22 tests.
Regressions include two pending panels, an earlier completion while a later
request remains live, legacy pointer recovery, exact saved errors, malformed
and mismatched replies, concurrent status reads and serialized mutations.
git diff --check passed. No live Steam client or hardware was exercised.
