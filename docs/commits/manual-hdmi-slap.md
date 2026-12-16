# Manual HDMI Slap

## Problem

A display refresh can restore a blank picture but cannot select the PC after another player claims the TV. People waiting for a USB-CEC adapter need to check prerequisites without touching the bus or losing their current shortcuts.

## Decision

Offer a read-only check and a guided test for one Pulse-Eight serial adapter. Read the PC route from HDMI EDID and allow a reviewed override. Use the system Python libCEC binding in a bounded process with a dynamically allocated recorder address. Save the shortcut choice only after a live test, visual confirmation and consent. Keep automatic triggers, direct screen tests and the Pro 3 Steam request independent. Migrate only a matching, unedited Plasma launcher with a verified key.

## Affected paths

- `src/button_buddy/{cec,cec_edid,cec_worker,cli}.py` implement discovery, testing, dispatch and recovery.
- `src/button_buddy/{pad_shortcuts,pro3,session,shortcut}.py` route deliberate presses.
- `web/src/pages.tsx`, `web/dist/assets/app.js` and `src/button_buddy/gui/{shortcut_wizard,user_guide}.py` explain the hardware requirement.
- `README.md`, `CHANGELOG.md`, `docs/{README,hdmi-cec,display,user-guide,quick-setup,roadmap,controllers/pro3,architecture/README}.md` cover setup, undo, event ownership and the pending hardware trial.
- `tests/test_{cec,cec_edid,cec_worker,pad_shortcuts,pro3,session,shortcut}.py` cover the hardware boundary, consent, launchers and routing.

## Constraints

The feature is off by default. Never power down a competing player, issue a standby request or blank displays as an error fallback. Opening libCEC can change adapter settings. A send result does not prove the TV changed inputs. Preserve manual DPMS and leave untested hardware unverified.

## Verification

- Ran Python unittest discovery for `test_cec*.py`, `test_dpms.py`, `test_documentation.py`, `test_pad_shortcuts.py`, `test_pro3*.py`, `test_session.py`, `test_shortcut.py`, `test_controller_wake.py`, `test_guide_button.py`, `test_startup.py`, `test_reconnect.py` and `test_quicksetup.py` in an isolated user environment. All 213 tests passed.
- `./bin/8bitdo-linux cec status` found the connected HDMI route and reported missing bindings and hardware. `./bin/8bitdo-linux cec setup` stopped before prompting or saving. `node --check web/dist/assets/app.js` and `git diff --check` passed.
- The libCEC transport, HDMI display samples and Plasma calls in automated tests are simulated. Follow `docs/hdmi-cec.md` with the adapter to verify USB permissions, the actual input, controller repeats, competing inputs, picture and audio.
