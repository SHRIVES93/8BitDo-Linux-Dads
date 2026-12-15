# Browser setup reference

## Problem

The setup and wake references still described the native preview. The browser guide implied that reviewing a wake change applied it.

## Decision

Keep the walkthrough in the user guide. Link to the tagged native instructions, separate review from confirmation, and explain optional hubs and persistence. Keep commands, recovery, state checks and trial history in the references.

## Affected paths

- `docs/user-guide.md`, `docs/setup.md`, `docs/quick-setup.md`, `docs/usb.md` and `docs/wake.md` cover setup.
- `docs/power-on.md`, `docs/power/README.md` and `docs/diagnostics.md` share the shutdown guidance.
- `docs/architecture/README.md` traces `Wizard.tsx`'s `reviewWake` to `browser_api.py`'s `_wake_plan` and `_wake_apply`.

## Constraints

Preserve per-connection identity, shared hub behavior, explicit approval and undo. Keep physical sleep wake, shutdown power-on and display recovery separate.

## Verification

Ran `python3 -B -m unittest discover -s tests -p PATTERN` for `test_documentation.py` (3), `test_browser_api.py` (49) and `test_usb_wake.py` (32). All passed on focused snapshots. Compared controls to the browser source and v0.32.0 guides. No live hardware or interactive browser test.
