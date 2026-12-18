# Controller wake test guidance

## Problem

Putting the PC to sleep can leave a wireless controller connected. Waiting
for it to idle can miss the disconnect and reconnect that the trial needs.
Unplugging the receiver instead can clear temporary wake settings.

## Decision

For a USB receiver, check input and switch off the controller before each
trial. Leave the receiver in place. For PC Bluetooth, keep the controller
connected until sleep so `browser_api._resolve_target` can verify it, then
turn it off if needed. Show the selected model’s steps beside the test and
repeat the wake action at confirmation. Keep the cable connected for wired tests.

Nintendo documents a [single SYNC press](https://en-americas-support.nintendo.com/app/answers/detail/a_id/56727/)
to reset a classic controller and a [longer press for pairing](https://www.nintendo.com/en-gb/Support/Troubleshooting/How-to-Pair-the-Nintendo-64-Controller-2067436.html).
Wait for the player lights to go out before continuing.

## Affected paths

- `web/src/Wizard.tsx` supplies the steps in `wirelessTest` and `TrialTools`.
  `web/src/App.tsx` covers F1 help. The offline build and Playwright flows
  are in `web/dist` and `web/e2e`.
- `src/button_buddy/gui` keeps the native wake question, help and confirmation
  aligned. `tests/test_setup_outcomes.py` checks the question.
- `docs/user-guide.md` owns the walkthrough. The wake, quick setup, Pro 3
  and hardware reporting guides point to it.

## Constraints

Keep USB settings, suspend confirmation and receiver identity checks intact.
`controller_wake.prepare` snapshots inputs before sleep and `match` looks
for a new input after resume. A reconnect alone cannot identify the wake
source. Keep PC wake, picture, sound and Steam results separate.

## Verification

In `web/`, `npm ci`, `npm run check`, `npm test` (26 tests) and two
`npm run build` runs passed. Both builds produced identical JavaScript.
Twenty focused Playwright cases passed in Chromium and Firefox. The
Firefox Bluetooth case received a 404 during a simultaneous rebuild and
passed when rerun against the finished bundle.

The focused Python suite ran 218 tests with three skipped and no failures.
`python3 tools/hardware_docs.py check` passed. Physical suspend, controller
reconnection and TV behavior still need hardware testing.
