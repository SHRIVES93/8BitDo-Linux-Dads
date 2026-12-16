# Record Pro 3 results with the receiver in a case port

## Problem

The catalog described the Pro 3 as untested and the hub result could
mislead someone using the receiver directly.

## Decision

Keep the original hub observation. Record the direct receiver tests,
including the reboot, separately. Link the catalog and controller
guide to the hardware notes and mark support per feature.

## Affected paths

The observations in `src/button_buddy/compatibility.py` and
`src/button_buddy/controller_catalog.py` feed the matrix and catalog.
See `docs/controllers/`, `docs/hardware-notes.md`, `docs/display.md`,
`docs/pudgy-approved.md`, `docs/roadmap.md` and the hardware and
controller catalog tests.

## Constraints

Keep the wake source and audio reliability open. These results cover
the tested XInput setup on CachyOS. A physical restore test is pending.

## Verification

Both sleep trials on the December 16 preview ended with a picture after
Home. The second followed a reboot. XInput and the shared setting
persisted. The hardware and controller catalog suites passed 23 tests.
