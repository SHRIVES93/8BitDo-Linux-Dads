# Keep zoom with everyday controls

## Problem

A feature heading and a separate navigation link put screen size ahead of first setup.

## Decision

Start the guide with controller setup. Keep the Size menu, default and shortcuts with navigation help. Use the same approach in the offline guide and browser FAQ.

## Affected paths

- `README.md`, `docs/user-guide.md`, `docs/decky.md` and `web/README.md`
- `src/button_buddy/gui/user_guide.py` (Home help text)
- `web/src/pages.tsx` (help question) and the rebuilt `web/dist/assets/app.js`

## Constraints

Keep all sizes, shortcuts, focus behavior and controller navigation unchanged.

## Verification

- 257 focused Python tests passed, including all four documentation tests. Checked 479 local links.
- In `web`, `npm run check`, `npm test` (26 tests) and `npm run build` passed. Only the help question changed in the bundle.
- `npm run format:check` flagged the same existing differences in pages.tsx, WakeResearch.tsx, Wizard.tsx and index.html on both revisions.
- No physical TV or controller tests were run.
