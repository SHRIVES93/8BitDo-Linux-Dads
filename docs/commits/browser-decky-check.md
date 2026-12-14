# Browser decky check

## Problem

The browser migration omitted the native interface's explicit optional Decky
prerequisite check. General system readiness deliberately excludes that scan,
so users otherwise lose the check when opening the new default interface.

## Decision

Expose one read-only `decky_check` action using the existing report and human
summary. Keep optional Loader/plugin inspection separate from core readiness;
the browser can offer the same explicit check without installing Loader or
claiming that Steam's interface has been validated.

## Affected paths

- `src/button_buddy/browser_api.py`: allowlisted read action and shared report.
- `tests/test_browser_api.py`: explicit-only, no-write and strict-parameter
  regression.
- `docs/development/browser-api.md`: action contract.

## Constraints

No package install, Loader download, user-unit change, operation receipt or
implicit scan. Existing discovery bounds and unknown-state distinctions stay
in `decky.py`; the adapter does not duplicate them.

## Verification

- `python3 -B -m unittest discover -s tests -p test_browser_api.py -v`:
  45 passed.
- The new regression confirms normal system checks do not invoke Decky,
  explicit inspection writes no preferences/receipts and extra mutation
  parameters are rejected.
- Live Steam/Decky UI and controller hardware were not exercised.
