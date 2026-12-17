# Steam Guide Button Chord layout

## Problem

Rebuilding a four-key chord by hand in Steam is easy to get wrong. The
PudgyPad community layout sends the default key combination. People using
another letter or keeping existing Guide chords need a manual option.

## Decision

Offer a Steam preview from TV & Steam and Settings. Check the live Plasma
shortcut, review the choice and register or reuse it before requesting the
layout. Tell people to save custom chords before applying the full layout.
Provide a keyboard and controller test they can perform while Linux is awake.

## Affected paths

- `web/src/pages.tsx` owns ShortcutTools. `Wizard.tsx` uses the setup plan in
  `types.ts` to skip duplicate Pro 3 mappings. `App.tsx` includes F1 help.
  The offline browser bundle and browser tests in `web/e2e` follow those paths.
- `src/button_buddy/browser_api.py` reports the saved layout for the selected
  receiver and validates the reviewed option. `shortcut.prepare()` passes a
  fixed layout request to `open_steam()` through the existing client launcher.
- The README, changelog, user guide, display reference, event map and browser
  API describe the choice, testing and recovery.

## Constraints

Only Ctrl+Alt+Shift+R matches the preset. Accept no browser-provided URI.
Steam owns preview and application. Preserve a working desktop shortcut if the
Steam request fails. A launch request cannot establish a passing controller
test. A saved Pro 3 layout can resume handling Home + X after reconnection.

## Verification

`python3 -B -m unittest discover -s tests` ran 971 tests with 63 skipped and
no failures. The shortcut and API tests simulate Plasma, the Steam launcher
and Pro 3 state. In `web/`, `npm run check` and `npm test` passed (26 tests).
Two `npm run build` runs produced matching bundles using the available
TypeScript 5.9.3 compiler. CI uses the pinned compiler and runs the Chromium
and Firefox tests. No local browser binary was available.

Verify preview availability, the controller type, Apply Layout, Guide + X
and TV audio on the target Steam and Plasma desktop. Recheck Home + X with
the managed Pro 3 layout and confirm a single refresh.
