# Local display setup

## Problem

A remote desktop may show the receiver even when the PC’s sign-in screen
has controller access. An SSH session may have no display. Players need to
know where to run setup before a permission error interrupts them.

## Decision

Put a short note before connection instructions for new and saved controllers.
Ask players to check picture and sound on the TV or monitor they plan to use.
Keep recovery instructions in F1 help and explain the next step when a desktop
is inactive or unavailable.

## Affected paths

`web/src/Wizard.tsx`, `web/src/pages.tsx` and the rebuilt `web/dist/assets/app.js`
cover the browser flow. The native equivalents are in `src/button_buddy/gui`
under quick_setup, setup_outcomes and user_guide. `src/button_buddy/session.py`
explains the session checks. `docs/user-guide.md` links to
`docs/troubleshooting/README.md`. Regression checks are in `web/e2e/app.spec.ts`,
`tests/test_api.py` and `tests/test_user_guide.py`.

## Constraints

Keep session checks and hardware permissions unchanged. Avoid guessing that a
remote connection is active. Users with a shared desktop can still view status
and edit controller labels.

## Verification

The local host suite ran 844 tests with 61 environment skips. The TypeScript
check, browser build, 26 web unit tests and 30 Chromium tests passed. The full
note fit in a 1920 by 1080 browser window at 150% and 200% zoom. The text
wrapped at 390 pixels without horizontal scrolling. Physical controller,
TV and remote session behavior still need a hardware test.
