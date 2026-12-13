# Shared settings concurrency

## Problem

The desktop and a companion can edit the same preferences while login repair or automatic setup is active. Atomic file replacement alone does not prevent lost updates, an outdated desktop form, or rollback overwriting another client's new choice.

## Decision

Use one reentrant cross-process transaction for preferences, their saved login profile, and automatic setup revalidation/rollback. Give settings snapshots a revision and reject stale form saves. Refresh the desktop baseline after setup and restore while preserving unsaved edits made during other work. Provide an explicit Reload settings action.

## Affected paths

`config.py` owns transactions, revisions, snapshots and guarded saves. `startup.py` shares that lock. `quicksetup.py` covers revalidation and rollback with it. The desktop settings, setup callbacks and restore action keep their revisions current. Configuration, setup and GUI tests cover competing edits and callback behavior.

## Constraints

Retain the existing config format, atomic replacement, startup lock filename and permission boundaries. Status reads must not create preferences. A stale save must not change the file or perform a display test. Package installation remains outside the settings lock. Preserve user edits made while a worker is busy.

## Verification

Ran `/usr/bin/python3 -B -m unittest tests.test_config_concurrency tests.test_startup tests.test_quicksetup tests.test_reconnect tests.test_shortcut tests.test_quick_gui tests.test_gui -v`: 57 passed, three real-Tk tests skipped because this executor has no X server. Tests include a real competing writer blocked until setup rollback finishes. `git diff --check` passed. The required Linux source job runs the Tk tests under Xvfb; physical controller/display trials remain pending.
