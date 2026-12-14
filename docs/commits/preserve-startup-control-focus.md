# Preserve startup control focus

## Problem

The first hosted browser run consistently failed the Chromium gamepad activation case and intermittently failed Firefox. Its trace shows the navigation button being focused while startup still displays its loader, followed by the initial page render before the simulated A press. The startup heading-focus effect can steal an already selected control; the gamepad then consumes the press on the heading without navigating. A real keyboard or controller user can encounter the same race while local reads finish.

## Decision

Preserve existing focus when the first page finishes loading. Focus that initial heading only when the document body still holds focus; continue focusing headings on subsequent page navigation. Make the gamepad regression hold operation discovery pending, select the navigation button during loading, and assert that focus survives the completed startup before pressing A. Retain the existing destination-heading and D-pad assertions, and explicitly wait for the intentional destination-heading focus before testing the next directional movement.

## Affected paths

`web/src/App.tsx` tracks the first loaded page in its heading-focus effect. `web/e2e/app.spec.ts` controls bootstrap completion in the gamepad case and asserts the relevant focus transitions. `web/dist/assets/app.js` is regenerated from the source.

## Constraints

Do not defer input by arbitrary sleeps, weaken activation assertions, change controller mappings, or remove accessible heading focus after normal navigation. Startup authorization and interrupted-operation discovery still complete before mutations become available. This change does not certify physical controller hardware.

## Verification

`npm ci`, `npm run format:check`, `npm run check`, `npm test`, and `npm run build` pass; all 23 Node cases pass and the strengthened Playwright case compiles. The retained hosted Chromium trace was inspected to identify the startup ordering. Local browser execution remains unavailable because this environment has no usable browser binary and pinned Playwright downloads were previously rejected with HTTP 403. Hosted Chromium and Firefox execution of the strengthened regression is required before acceptance.
