# Readable mobile navigation

## Problem

The first hosted Chromium and Firefox screenshots showed narrow-screen navigation labels split inside individual words at both 150% and 200% interface size. The mobile header kept six columns while larger rem-based padding and icons consumed the available width, and arbitrary word wrapping hid the overflow from the existing horizontal-scroll assertion.

## Decision

Use three columns for the narrow-screen navigation and two at 200% interface size. Keep complete words together, center the labels, and give their text a 12px minimum while preserving the existing larger zoom-scaled size. Extend both mobile browser cases to inspect each word's rendered range: every word must occupy one rectangle contained in its button's content box. Keep the horizontal-scroll checks and screenshots as separate evidence.

## Affected paths

`web/src/styles.css` changes only the narrow-screen navigation layout and labels. `web/e2e/app.spec.ts` adds the shared word-fit assertion to the existing 150% and 200% cases. `web/dist/assets/app.css` is regenerated from the source.

## Constraints

Preserve navigation labels, accessible names, DOM order, keyboard/gamepad order, and desktop layout. Reflow the existing navigation instead of introducing a new menu. Screenshots remain review artifacts, not release artwork. This fix does not establish physical controller or TV compatibility.

## Verification

`npm run format:check`, `npm run check`, `npm test`, and `npm run build` pass; all 23 Node cases pass and the strengthened browser specifications compile. The observed defect is present in both browsers' retained 390px-wide hosted screenshots. This host still lacks a usable local Playwright browser, so hosted Chromium/Firefox execution and inspection of the updated mobile screenshots remain required before acceptance.
