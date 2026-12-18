# Direct Bluetooth for Quiver layouts

## Problem

The XInput calibration expects a USB receiver. An NSO N64 controller paired
with the PC has its own Linux inputs and may lack the browser’s standard
Xbox-style button layout.

## Decision

Start with Direct Bluetooth. Look for one connected N64 gamepad with the
expected Bluetooth ID, Linux driver and button and axis capabilities.
Use the [kernel button definitions](https://github.com/torvalds/linux/blob/v6.18/drivers/hid/hid-nintendo.c#L474-L490)
in SDL’s ascending key-code order. Keep the projects’ separate digital
C bindings and send ZR to Back. Set the [Nintendo Classic driver hint](https://wiki.libsdl.org/SDL2/SDL_HINT_JOYSTICK_HIDAPI_NINTENDO_CLASSIC)
for that launch so SDL uses the Linux inputs the check inspected.

## Affected paths

- `src/button_buddy/quiver.py` checks sysfs in `_bluetooth_guid()` and
  builds each profile in `layout()`. The browser API accepts a connection
  choice and rejects XInput samples for Bluetooth.
- Settings and F1 help in `web/src/QuiverLayout.tsx` and `App.tsx`, the
  browser bundle, the Quiver guide, event map, API reference and changelog
  explain selection and removal.
- `tests/test_quiver.py` and the Quiver Playwright fixture and tests check
  direct mapping, fallback, input isolation and switching connections.

## Constraints

Do not discover, pair, modify wake permissions or read Bluetooth addresses.
Reject ambiguous or unknown input layouts. The driver hint affects Nintendo
Classic pads in this game. Remove both settings to undo. The adapter path
still needs calibration. A correct layout says nothing about wake support.

## Verification

The 91 tests in test_quiver, test_browser_api, test_bluetooth_controllers
and test_documentation passed with Python 3.14. In web/, npm run check,
npm test and two identical npm run build outputs passed. All three Quiver
Playwright cases passed in Firefox with locally routed assets and mock data.

A separate virtual joystick probe ran 49 state checks per game on both
SDL 2.28.5 and 2.32.74 using the generated flags. It covered simultaneous
C buttons, the stick, triggers, ZR, releases and later database loads.
Check real hardware detection, Quiver launch and gameplay on a directly
paired controller. No physical wake or pairing test was performed.
