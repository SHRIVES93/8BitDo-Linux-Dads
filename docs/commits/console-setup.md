# Console setup

## Problem

A PC can wake into Steam but still need a mouse or password at the TV.
The login repair service restores PudgyPad preferences. It does not configure
desktop sign-in or start Steam at login. Players should be able to change
those behaviors independently without weakening account protection by default.

## Decision

Offer Console setup in TV & Steam and Settings. Review one change at a time.
Use XDG Autostart for Big Picture, Plasma’s Hide Cursor effect for the
five-second timeout and KConfig for automatic screen locking. Require separate
risk acknowledgments for disabling automatic locking and opening KDE’s
automatic login controls. Leave account choice and authorization to KDE.

## Affected paths

- `web/src/ConsoleSetup.tsx`, Wizard, Settings, F1 help, the confirmation
  dialog, operation labels, styling and the corresponding offline bundle.
- `browser_api._console()` checks the active desktop and a fresh fingerprint.
  `console_setup.py` owns Plasma review, restore and the KDE handoff.
  `console_steam.py` reuses `steam.steam_command()` and checks launcher ownership.
  Browser launch and service identity include XDG configuration directories.
- The user guide, setup and browser references, architecture, installation,
  README and changelog link the choices to recovery.

## Constraints

Keep ordinary setup, login repair, suspend and wake behavior independent.
Do not modify manual locking, display power, account passwords or the display
manager configuration. Preserve foreign launchers and restore only managed
preferences. Keep an undo record if rollback cannot complete.

## Verification

Local `python3 -B -m unittest discover -s tests` ran 966 tests with 63
skipped and no failures. These include 16 new console tests with temporary
settings and simulated desktop calls. In `web/`, `npm run check`, `npm test`
(26 tests) and two matching `npm run build` runs passed with the available
TypeScript 5.9.3 compiler. It also reproduced the original bundle before
editing. CI uses the pinned TypeScript 7 compiler.

`bash -n tests/plasma-smoke.sh` passed. Real KConfig tools and the browser
flows in `web/e2e/console-setup.spec.ts` need CI. The local Chromium binary
was missing and its download was blocked. Test actual sign-in, Steam, cursor
timing, manual locking, idle, suspend and KDE approval on the target PC.
