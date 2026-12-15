# PudgyPad names for Pro 3 setup

## Problem

The Pro 3 preview predated the project rename. Steam and the desktop service would show a different name from the launcher, and guide requests would return the older command.

## Decision

Use APP_NAME for the virtual pad and new service descriptions. Accept either exact generated service template so testers can still change or remove an earlier layout. Use the installed pudgypad command in the guide and all three connection templates.

## Affected paths

- `src/button_buddy/pro3.py` (unit_text and saved) and `src/button_buddy/pro3_input.py` (run)
- `docs/controllers/pro3.md` and `tools/controller_guide.py` (STEPS and report help)
- `tests/test_pro3.py`, `tests/test_pro3_input.py` and `tests/test_controller_guide.py`

## Constraints

Keep service paths, executable paths, device IDs and input mapping stable. Refuse edited service files and preserve checks for overrides.

## Verification

All 32 tests passed with `python3 -B -m unittest tests.test_pro3 tests.test_pro3_input tests.test_controller_guide`. These include offline removal of a preview unit, rejection of an edited file, virtual device naming and portable guide links. The input and service tests use simulated devices. Steam and physical controller behavior still need a field test.
