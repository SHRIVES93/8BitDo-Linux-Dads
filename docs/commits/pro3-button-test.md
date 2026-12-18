# Check Pro 3 Home shortcuts before using them

## Problem

A missing TV refresh could mean that the shortcut never reached the
active layout. Testing Home + B normally puts the computer to sleep.

## Decision

Use the running input relay for a reviewed 20-second button check.
Show live flags for Home and each chord using the selected layout.
Keep the virtual controller connected and pause its Home actions.
Stop prompting early and drain late events before resuming shortcuts.

## Affected paths

The helper in `src/button_buddy/pro3.py`, `pro3_input.py` and
`pro3_test.py` talks to `browser_api.py`. The Connect panel lives in
`web/src/Wizard.tsx` and ships in `web/dist/assets/app.js`. See
`tests/test_pro3*.py`, `web/e2e/`, `docs/controllers/pro3.md` and
`docs/development/browser-api.md` for checks and usage.

## Constraints

Match the desktop user, service PID, input node, port, ID and layout.
Bind each review to one relay challenge. A delayed operation receipt
must never by itself invite a button press. Losing the test socket
leaves the saved layout usable. Steam may still see raw HID input.

## Verification

232 focused Python tests passed locally. The sandbox skipped one
live Unix socket test, which also runs in Linux CI. Simulated inputs
checked all three gestures, suppression, expiry and reconnect. Browser
cases cover both layouts, cancellation and stale status. The TypeScript
check, 26 browser unit tests and two identical builds passed. Hardware
validation with the updated service is still needed.
