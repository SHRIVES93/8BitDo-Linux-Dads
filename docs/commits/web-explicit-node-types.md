# Web explicit Node types

## Problem

Browser tests and Playwright configuration depend on ambient Node declarations.
TypeScript 6 and 7 no longer discover every global @types package by default;
the compiler upgrade in PR #45 reports TS2591 for process and node: imports.

## Decision

Explicitly include the installed node declarations in the existing shared browser
and test compiler configuration. Keep the target, module resolution, strictness,
DOM libraries and output paths unchanged.

## Affected paths

`web/tsconfig.json`.

## Constraints

Keep TypeScript 5.9.3 and Node 22 declarations in this preparation commit.
No runtime Node dependency, renderer behavior or generated asset changes.

## Verification

On Node 24.24.0 with the existing lockfile and compiler, npm ci, npm run check,
npm test (26 passed) and npm run build succeeded. The rebuilt app.js matched
the Git blob on upstream main. Hosted browser integration remains required.
