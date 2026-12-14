# Keep recovery status available

## Problem

A malformed settings file aborted the complete companion status request. Missing,
failed and unreachable services were all rendered as stopped, hiding how to recover.

## Decision

Collect settings, diagnostics and service observations independently. Preserve unreadable
settings and expose an explicit unavailable reason without substituting defaults.
Decky accepts that recovery response, disables edits and shows the actual service state.
Service enablement also checks settings at the API boundary, even for a direct caller.

## Affected paths

`src/button_buddy/api.py`, Decky protocol/client/view, API and client regressions,
and the local API contract documentation.

## Constraints

API 1 remains additive for healthy responses. Older clients safely reject unavailable
settings. Process activity is not physical hardware verification. No automatic repair,
new listener, privileged action, telemetry or configuration replacement is introduced.

## Verification

`python3 -B -m unittest discover -s tests -p test_api.py -q`: 27 tests passed,
including corrupt files, unavailable systemd, failed diagnostics and action guards.
Decky client tests and TypeScript checking are run with this change. Physical display,
audio, controller wake and live Decky navigation remain untested in this environment.
