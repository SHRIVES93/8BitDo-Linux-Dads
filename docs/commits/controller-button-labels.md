# Controller button labels

## Problem

The setup and recovery instructions named only the Xbox button. Controllers
with a Guide or Home label could appear unsupported or make the same steps
hard to follow. General instructions also assumed that the X button was blue.

## Decision

Use Xbox/Guide/Home for the central system button throughout current player
instructions, including the standalone refresh trigger and optional shortcut.
Explain at the main setup and help entry points that these are alternative
labels for one button. Name the receiver choice First Xbox/Guide/Home tap after
connection so its one-refresh behavior is clear.

Use X without a color assumption, identify the existing illustrations as an
Xbox-marked example, and retain legacy heading anchors when updating guide
links. Regenerate the hardware summary and shipped offline browser bundle.

## Affected paths

Browser and Decky labels; Python setup, watcher, shortcut and diagnostic
messages; native setup and offline help; current README, setup/recovery and
testing guides; issue-template labels; image alt text; generated hardware
summary; existing text-dependent test fixtures and assertions.

## Constraints

Keep the lowercase xbox trigger identifiers, saved settings, CLI flags and API
enums compatible. Preserve actual Xbox product and interface names, Steam's
Guide Button Chord Layout menu label, manufacturer-specific pairing controls,
and historical observations and commit records.

The watcher still resolves Linux BTN_MODE from the physical joystick's button
map. This change does not alter detection, device scoping, permissions, input
ownership, wake behavior or Steam mapping. It does not establish physical
support for another controller or connection mode. Reuse existing artwork.

## Verification

The focused existing Python suite passed 119 tests with two display-dependent
skips. Existing documentation tests passed both checks. Hardware summary
generation and its consistency check passed.

Browser TypeScript checking, all 23 client/navigation tests, and the offline
bundle build passed. Decky's 22 client tests, TypeScript check and bundle build
passed. Browser formatting and git diff --check passed. Existing browser
selectors and native-layout expectations use the new
labels; the required hosted workflow exercises Chromium, Firefox and desktop
layouts before merge. No new copy-only tests were added. Physical Home-button,
Steam, controller wake, TV and audio testing was not performed here.
