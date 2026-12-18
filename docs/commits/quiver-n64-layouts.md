# Quiver layouts for the NSO Nintendo 64 controller

## Problem

An 8BitDo adapter in XInput mode hides which controller is paired. A single
Steam layout on the launcher cannot represent both games’ default bindings.
Zelda’s dual-analog camera can also consume right-stick C inputs.

## Decision

Learn ten distinct inputs on the active Settings page. Translate each one
to an SDL2 output for the selected game and show a single launch flag the
player can save or remove through Quiver. Use digital C alternatives and
leave analog movement, the D-pad and Guide in place. Show the manual Steam
targets even when the launch flag is unavailable.

The references are [Zelda’s defaults](https://github.com/Zelda64Recomp/Zelda64Recomp/blob/v1.2.2/src/game/input.cpp#L398-L467),
[Banjo’s overrides](https://github.com/BanjoRecomp/BanjoRecomp/blob/v1.0.2/src/game/config.cpp#L180-L221),
[base bindings](https://github.com/N64Recomp/RecompFrontend/blob/d0d90ba49f46f4896aaeda362056c21b1e342561/recompinput/src/input_mapping.cpp#L37-L62)
and [Quiver’s launch parser](https://github.com/QuiverLauncher/quiver-launcher/blob/v4.0.0/apps/launcher/src-tauri/src/launch.rs#L163-L188).

## Affected paths

- `src/button_buddy/quiver.py` owns library detection, receiver checks,
  default bindings and flag generation. `browser_api.py` exposes a read.
- `web/src/QuiverLayout.tsx`, `quiver-input.ts` and `navigation.ts` collect
  presses without sending them to the page controls. Settings, F1 help,
  the offline bundle and the user guide cover applying and undoing flags.
- `tests/test_quiver.py`, `web/tests/quiver-input.test.ts` and
  `web/e2e/quiver.spec.ts` cover the host, capture and review flows.

## Constraints

Only support the two inspected Linux builds with the matching xpad input
shape and a standard-mapped browser pad. Do not execute Quiver metadata,
export existing flags, change Steam files, grab input devices or assign a
verification badge. SDL may match other controllers with the same USB ID
inside the selected game. Shared or missing signals need an adapter change.

## Verification

The nine Quiver tests, 67 browser API tests and four documentation checks
passed with Python 3.14. The full headless suite ran 980 tests with 63
skipped. Five loopback tests and one runtime lock test were blocked by
the sandbox. All six failed identically on the unchanged base. Rerunning the remaining
974 tests gave 911 passes and 63 skips.

In `web/`, offline `npm ci`, `npm run check`, `npm test` (31 cases) and
two matching `npm run build` runs passed. Both Quiver Playwright tests
passed in Firefox with locally routed static assets and a mocked API.
Chromium and real loopback transport still need CI.

A separate virtual joystick probe checked both profiles on SDL 2.28.5
and 2.32.74, including opposite axis directions, release, simultaneous
inputs and mapping priority. Local read-only checks found both projects
and the receiver. Test actual NSO presses in each game through Quiver and
the Steam shortcuts, check for duplicate inputs and confirm removal.
