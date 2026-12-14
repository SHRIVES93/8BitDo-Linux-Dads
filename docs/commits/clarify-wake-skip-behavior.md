# Clarify wake skip behavior

## Problem

The setup guides described skipping USB wake as continuing without changing
settings. After an earlier failed or partially rolled-back attempt, that could
imply skipping restores the original settings. The application already reports
that skipping makes no further changes and retains the failed attempt's result.

## Decision

Clarify that Skip USB wake makes no further changes and does not undo an earlier
attempt. Use that wording in the first-setup walkthrough and quick-setup
reference so both match the existing recovery behavior.

## Affected paths

- `docs/user-guide.md`: first-setup USB wake instruction.
- `docs/quick-setup.md`: explanation of the explicit skip action.

## Constraints

Documentation only. Keep the runtime behavior, manual restoration controls and
historical context notes unchanged. Other current wake documentation already
describes skipping as applying no new choice and needs no correction.

## Verification

- Reviewed current user documentation for skip wording that could imply undo.
- The two `tests.test_documentation` checks and both existing skip regressions
  in `tests.test_guided_devices_gui.GuidedDeviceCallbacks` passed: four tests,
  no skips. They cover no writes on skip and retention of an earlier failed
  attempt's uncertain result.
- `git diff --check` passed for these documentation changes.
