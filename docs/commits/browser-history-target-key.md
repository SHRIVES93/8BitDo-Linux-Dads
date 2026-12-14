# Browser history target key

## Problem

The history connection selector used JSON serialization as its value while
other browser controls used the canonical exact-target key. Property ordering
and the empty choice could leave a selected binding unmatched in the menu.

## Decision

Use the shared target key for both option values and the selected value, and
use its empty-string representation for no selection. Regenerate the bundled
browser script from the reviewed source.

## Affected paths

- `web/src/components.tsx`: `SelectTarget` value matching.
- `web/dist/assets/app.js`: deterministic generated production bundle.

## Constraints

Keep USB port plus ID and Bluetooth radio plus address as distinct exact
identities. Do not silently choose another controller or change hardware when
the user clears the selection.

## Verification

- `npm test` in `web`: 23 client/navigation tests passed.
- `npm run build`: passed; source and generated output match the final
  independently reviewed frontend commit.
- Hosted Chromium/Firefox cases cover history selection and selected support
  download. Those browser executions remain the required integration gate.
