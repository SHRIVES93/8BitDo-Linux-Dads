# Review a docked Pro 3 before sleep

## Problem

The saved gamepad disappears when the receiver switches to its idle ID.
The browser would reject a sleep test following the guide.

## Decision

Scan again before the dialog and review the idle ID on the saved port.
For this trial only, match the exact Pro 3 profile and inactive named
receiver before clearing old observations and again before suspend.
Save observations only when the active gamepad returns.

## Affected paths

`web/src/Wizard.tsx`, `web/dist/assets/app.js`, `web/e2e/fixture.ts` and
`web/e2e/pro3.spec.ts` cover the dialog and cancellation. The checks in
`src/button_buddy/browser_api.py` and `tests/test_browser_api.py` cover
the target and saved results. See `docs/controllers/pro3.md` and
`docs/development/browser-api.md` for the test steps and request.

## Constraints

Never change the saved port, accept a competing label, or allow the
idle ID as a substitute for input, layout, wake or Steam commands.

## Verification

183 focused Python tests passed across setup, verification, browser,
Pro 3 and USB wake suites. The bundle passed Node syntax and whitespace
checks. CI runs the browser flow. Suspend was mocked for this change.
