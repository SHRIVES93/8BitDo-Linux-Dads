# Set up PC Bluetooth in the browser wizard

## Problem

Pairing from Connect sent players to a separate page. Returning could
start a second label. USB wake covered a radio shared by several devices,
but the wizard could neither show nor change the selected gamepad’s own
Bluetooth wake permission.

## Decision

Share the Bluetooth page’s pairing controls with Connect. Keep the current
label, identify the radio and show its physical USB connection when known.
Offer power-on with confirmation, scan on request and ask separately about
trust. Confirm the controller still appears as a gamepad on the selected
radio before linking. Give the Bluetooth controller and its USB radio
separate wake controls. Let players continue if either setting is missing.

## Affected paths

- `web/src/pages.tsx` shares `BluetoothPairing` with `Wizard.tsx`. The
  wizard refreshes connected gamepads after pairing and checks the radio
  and address. The app help, client labels, types, CSS and bundle follow it.
- `src/button_buddy/browser_api.py` checks the selected adapter in
  `_bluetooth_power_on` and paired gamepad in `_bluetooth_wake`.
  `bluetooth.py` reads and sets the optional BlueZ permission.
  `verification.contexts` marks affected observations stale on changes.
- The user guide owns the walkthrough. The setup and wake references,
  browser API, architecture map and changelog describe the same boundaries.
  See the Bluetooth, browser API and verification tests under `tests/`
  and the wizard cases in `web/e2e/bluetooth-setup.spec.ts`.

## Constraints

Use the authenticated local service and desktop pairing agent. Keep
discovery on the default radio. The wizard never switches radios on its
own when a selected radio disappears. Reject a changed address and verify
each write. Keep USB policy behind its own review and authorization.
A controller paired to an 8BitDo USB receiver still uses the USB path.

## Verification

- `npm run check`, `npm run build` and all 26 browser unit tests passed
  in `web/`. All 98 Playwright tests passed in Chromium and Firefox with
  the local transport fixture enabled. Bluetooth hardware was simulated.
- Python unittest discovery ran 977 tests with 63 skips and no failures in
  a temporary home. The staged installer test also used a private
  `XDG_RUNTIME_DIR` to keep its fake install away from a running desktop
  service. The unisolated run hit read-only desktop lock files.
- Read-only sysfs inspection matched an Intel Bluetooth radio to its USB
  device. Live BlueZ pairing, permissions, administrator prompts, wake from
  suspend, controller input, display and sound still need a hardware test.
