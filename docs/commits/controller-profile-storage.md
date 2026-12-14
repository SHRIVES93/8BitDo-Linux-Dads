# Controller profile storage

## Problem

Setup previously had no durable way to distinguish two controllers of the same model or record the user's preferred player. USB vendor/product IDs identify a device type, and a receiver can serve more than one physical pad. Treating either as a unique controller or a live Steam player would be misleading.

## Decision

Store local controller labels in a private, versioned JSON file beside the existing configuration. Give every label a stable UUID, model, nickname, named color and optional preferred player. Link a label only to an explicitly selected USB port plus ID, or Bluetooth address plus adapter. Keep dated, user-confirmed Steam checks separate from preferences and clear them when the model, connection or player preference changes. Require snapshot revisions for all mutations and use the existing shared transaction with atomic replacement.

## Affected paths

`src/button_buddy/controller_profiles.py` owns schema validation, exact connection bindings, snapshots and local label changes. `tests/test_controller_profiles.py` covers identity, manual observations, concurrent writers, private writes, invalid files and failed replacement.

## Constraints

Do not call hardware discovery, configure devices, change Steam's order or rewrite existing settings. Read-only snapshots must create no files. Preserve malformed, newer-version, duplicate, oversized, symbolic-link and nonregular files for manual review instead of resetting them. Reject duplicate connection links and stale revisions. A saved USB link identifies a receiver at a port, not a unique pad behind it.

## Verification

Ran `/usr/bin/python3 -B -m unittest tests.test_controller_profiles tests.test_config_concurrency -v`: all 28 tests passed. The tests include a real competing process whose old snapshot cannot erase a newly saved label. Atomic replacement failure leaves the original bytes intact and removes its temporary file. No physical controller, Steam or wake behavior is inferred from these storage tests.
