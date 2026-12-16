# Verify shared hub wake

## Problem

Setup still suggested a fallback for a working Pro 3 root. Test history
always marked wake, picture and audio stale on this connection.

## Decision

Read the exact root and its owned rule. Accept a missing receiver switch
only with an enabled managed root and no conflicting policy. Compare the
root locally on the next check. Export only its state and policy flags.

## Affected paths

In `src/button_buddy`, `wake.py` reads the root, `quicksetup.py` describes
it and `verification.py` checks observations. `tests/test_quicksetup.py`
and `tests/test_verification.py` exercise these paths. `docs/wake.md`
explains the separate receiver and hub readings.

## Constraints

No automatic changes or inferred passes. Reject unknown hardware, unreadable
settings, edited rules and stale results. Keep other devices independent.

## Verification

All 57 focused setup and verification tests passed locally, including
changed hardware, rule removal, live state drift and sanitized exports.
The previous build retained the actual setting across reboot. Its updated
setup summary and test history still need a desktop check.
