# Pro 3 receiver wake test

## Problem

A Pro 3 can switch USB IDs on the same port. The wizard offered a wake
change even when Linux exposed no switch. Checking another port also risked
saving an idle receiver as the active connection.

## Decision

Show the selected port, current receiver ID, gamepad input and USB path
in Connect. Require explicit selection after an ID change. Offer a temporary
receiver-only review when a disabled switch is available. Keep recovery
available for existing policies and skip unusable wake changes.

## Affected paths

`web/src/Wizard.tsx` adds ReceiverWake and updates reviewWake. The browser
bundle in `web/dist/assets/app.js` includes the same changes. In
`src/button_buddy/browser_api.py`, _wake_plan and _wake_apply use the
existing transaction with replacement disabled. Tests cover this behavior
in `tests/test_browser_api.py`, `web/e2e/fixture.ts` and `web/e2e/pro3.spec.ts`.
The Pro 3 guide, user guide and browser API reference describe the scope.

## Constraints

Keep root hubs and host controllers read-only. Never adopt a changed ID,
overwrite a saved policy during this test or infer wake from reconnection.
The normal wake flow still supports reviewed external hub changes.

## Verification

The browser API and USB wake suites passed locally with 82 tests. The local
TypeScript transform reproduced the prior Wizard bundle section byte for
byte before updating it. Node syntax and Git whitespace checks passed.
CI runs the pinned browser build and both browser suites. On one PC the
direct receiver changed from 3109 to 310b without a wake switch in either
state. Actual receiver-only wake remains unverified.
