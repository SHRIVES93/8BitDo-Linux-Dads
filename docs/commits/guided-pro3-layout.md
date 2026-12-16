# Guided Pro 3 layout selection

## Problem

Owners need to identify their active 2.4 GHz receiver, choose a face layout and understand the Home shortcuts before applying any changes.

## Decision

Add the reviewed layout controls to Connect for the Pro 3 only. Explain the S/X switch, active Linux driver, optional dependency, sleep and refresh actions and a separate wake test. Offer removal even when a saved receiver is absent.

## Affected paths

web/src/Wizard.tsx and web/dist/assets/app.js provide the browser controls. web/e2e/fixture.ts and pro3.spec.ts cover selection, approval, switching, removal and the Rare model. The user guide and controller index link to docs/controllers/pro3.md.

## Constraints

Leave the existing generic controller wizard available. Keep firmware, physical wake and Steam recognition distinct from the chosen button positions. Do not promise successful hardware tests or generate release artwork.

## Verification

Checked new guide links and JavaScript syntax, and matched the original compiled Wizard section byte for byte before replacing it with the TypeScript output for the new wizard. The local npm registry was unreachable. The reproducible npm build and Playwright coverage require the browser CI job. A handset, Linux login, Steam, TV and sleep cycle remain untested.
