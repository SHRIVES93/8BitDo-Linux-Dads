# Pro 3 input tool feedback

## Problem

On a TV the page banner could be offscreen when an input tool install failed.
The receiver panel repeated the same prompt. Any missing core dependency
could also trigger that prompt even when Python could import evdev.

## Decision

Show the outcome next to the selected receiver. Keep the reason visible while
evdev remains missing. Recheck the receiver after a successful transaction or
on demand and show any separate input access problem. Identify missing core
tools by name and send the user to Help & recovery.

## Affected paths

`src/button_buddy/browser_api.py` classifies the dependency report and
`tests/test_pro3.py` checks that distinction. `web/src/Wizard.tsx` and the
rebuilt `web/dist/assets/app.js` present the result. `web/e2e/fixture.ts` and
`web/e2e/pro3.spec.ts` simulate installation outcomes. The recovery steps are
in `docs/controllers/pro3.md`.

## Constraints

Keep explicit approval, the reviewed package list and the existing operation
receipt. Check again only reads state. Installing tools leaves layout selection
and input permissions to the user.

## Verification

The host suite ran 840 tests with 61 environment skips and no failures. The
TypeScript check, browser build, 26 web unit tests and 30 Chromium tests passed.
Browser cases cover cancellation, unavailable authorization, incomplete and
successful installs, and a separate terminal install. The package manager and
input devices were simulated. A physical Pro 3 on CachyOS remains unverified.
