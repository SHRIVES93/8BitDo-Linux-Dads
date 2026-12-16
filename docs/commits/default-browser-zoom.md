# Default browser zoom

## Problem

The first setup screen and the reset shortcut used 150%, requiring an extra
step to reach the largest size when playing on a TV.

## Decision

Use a single 200% default for first launch, invalid or unavailable browser
storage and Ctrl+Shift+0. Keep all four choices in the Size menu.

## Affected paths

- `web/src/App.tsx` and `web/dist/assets/app.js` share the default between
  `initialZoom` and the keyboard handler.
- `web/e2e/app.spec.ts` covers startup, saved size after reload and reset.
- `docs/user-guide.md` and `web/README.md` describe the size setting.

## Constraints

Preserve valid sizes, including 150% saved by older builds. Leave browser
page zoom, system scaling and the optional Decky companion unchanged.

## Verification

Strict TypeScript compilation of the browser source and unit tests passed
with the available local compiler. All three test files passed under
`node --test .build/tests/*.test.js`. Four documentation tests passed under
`python3 -B -m unittest discover -s tests -p test_documentation.py`.

An isolated DOM check of the shipped JavaScript exercised fresh, invalid
and inaccessible zoom settings, all four saved sizes, keyboard controls,
the Size menu and opening controller setup at 200%. The changed compiled
sections matched the TypeScript output. The locked build and Playwright
runs require CI because the local npm cache lacks the pinned dependencies.
No physical TV was tested.
