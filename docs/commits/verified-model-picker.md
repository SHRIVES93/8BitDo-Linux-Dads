# Find a verified model and choose its finish

## Problem

A player searching by edition needs the right model and a way to
recognize the tested connection. Existing cards do not distinguish a
physical finish from the player's personal label color.

## Decision

Combine the verification filter with model, finish and edition search.
Show matching edition photos where available. Use the same colorway
picker at registration and during edits. Keep the selected finish on
the saved card and show the tested connection in setup.

## Affected paths

`web/src/Wizard.tsx`, `App.tsx`, `components.tsx`, `types.ts` and
`styles.css` supply the browser app in `web/dist/assets/`. Fixtures
and interaction tests live under `web/e2e/`. See `README.md` and the
controller, user and quick setup guides in `docs/`.

## Constraints

A finish is optional. Reset it on a model change, keep custom names
and preserve the saved connection during cosmetic edits. Use local
photos. The verification filter describes tested setups and cannot
replace the user's own connection and wake checks.

## Verification

The offline JavaScript passed Node syntax validation. The CSS matches
the source and whitespace checks passed. Added browser coverage for
combined filters, edition images, changing models, editing and reloading.
CI reproduces the packaged assets and runs Chromium and Firefox.
