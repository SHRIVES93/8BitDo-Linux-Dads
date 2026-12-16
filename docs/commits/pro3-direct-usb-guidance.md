# Pro 3 direct USB guidance

## Problem

Players see an unavailable receiver wake switch through a hub. Moving the
dongle without updating the saved port leaves Home shortcuts behind.

## Decision

Show a direct-port suggestion in Connect and USB wake when a named Pro 3
receiver has a hub and no switch. Explain the shared setting separately on
direct paths. Ask players to rescan and choose the active connection.

## Affected paths

`web/src/Wizard.tsx` shares receiverPath and Pro3WakeHint across both steps.
`web/dist/assets/app.js` ships the changes. `web/e2e/fixture.ts` and
`web/e2e/pro3.spec.ts` exercise a port change. `docs/controllers/pro3.md`
links to the single test recorded in `docs/hardware-notes.md`.

## Constraints

A hub cannot identify a charging dock. Preserve explicit port selection,
existing policies and read-only root hub handling. Keep the earlier hub
observation separate and leave the compatibility rating unchanged.

## Verification

The prior compiled Wizard matched the tracked bundle section byte for byte.
The updated bundle passed Node syntax and Git whitespace checks. The local
browser API and USB wake suites passed all 82 tests. CI runs the full browser
build and tests. One hardware trial used a separate temporary root hub
setting. Wake from a receiver-only switch remains unverified.
