# Pro 3 local session

## Problem

KDE Remote Desktop can leave the sign-in screen active on the physical PC.
The Pro 3 preview tried to open the gamepad in that state. Users saw a
permission error and had no way to tell that returning to their local desktop
could restore access.

## Decision

Use the same desktop check as the layout helper before offering input tools
or opening the gamepad. Keep saved status visible and explain when to retry.
Give separate recovery steps if the active desktop cannot read the gamepad.

## Affected paths

`src/button_buddy/browser_api.py` checks the session for the preview.
`src/button_buddy/pro3_input.py` handles a denied device open.
`tests/test_pro3.py` and `tests/test_pro3_input.py` cover both paths.
`docs/controllers/pro3.md` and `docs/development/browser-api.md` describe
the recovery steps and available choices.

## Constraints

Keep the existing approval and session checks for changes. Never switch a
session, unlock a desktop or change input permissions. An active local user
can still remove a saved layout with the receiver disconnected.

## Verification

All 128 focused tests passed. The local host suite ran 843 tests with 61
environment skips and no failures. A simulated KDE session with an active
greeter skipped the input probe. With the user back in the foreground,
Check again offered both layouts without applying either. A real Pro 3
still needs a local test.
