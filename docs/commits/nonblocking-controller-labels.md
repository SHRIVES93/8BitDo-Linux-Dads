# Nonblocking controller labels

## Problem

Controller label edits run on the desktop event loop. Waiting for the shared settings lock while a setup worker or login repair owns it can freeze navigation even though renaming a label is a small local operation.

## Decision

Add an optional nonblocking mode to the shared transaction. Decline both thread and process contention with the existing `SettingsConflict` error, release every acquired lock on errors, and allow the user to retry. Pass that option through all three controller label mutation APIs. Keep blocking behavior as the default for existing settings, startup, CLI and setup callers, including nested calls in the owning thread.

## Affected paths

`src/button_buddy/config.py` adds `transaction(blocking=False)`. `src/button_buddy/controller_profiles.py` exposes the same keyword for saves, removals and Steam checks. `tests/test_config_concurrency.py` and `tests/test_controller_profiles.py` exercise real thread/process contention, nested ownership, failed operations and successful retry without lost labels.

## Constraints

Retain the `startup.lock` filename and shared serialization with login repair. Busy label edits must leave saved data unchanged. A declined process lock must also release the thread guard. Read-only snapshots remain available, and Steam checks continue to record only explicit user observations.

## Verification

Ran `/usr/bin/python3 -B -m unittest tests.test_controller_profiles tests.test_config_concurrency tests.test_startup tests.test_quicksetup tests.test_shortcut tests.test_api`: all 124 tests passed. The 34 profile/concurrency tests include competing processes and threads, nonblocking nested calls, cleanup after exceptions and retries of each label mutation. `git diff --check` passed. A broader intermediate run reached 136 passes and one GUI import error while the separate controller catalog module was still being restored; the complete GUI suite must run after that integration is present. Physical device tests remain separate.
