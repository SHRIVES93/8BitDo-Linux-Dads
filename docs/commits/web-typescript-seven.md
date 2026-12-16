# Web TypeScript seven

## Problem

PR #45 proposes a native compiler upgrade but fails with implicit Node type
discovery. The browser build uses the standalone compiler CLI and does not
need the old JavaScript compiler API.

## Decision

After explicitly declaring Node typings, pin TypeScript 7.0.2 for web only.
Regenerate and verify its npm lockfile using the registry. Keep the separate
Decky compiler on its upstream adapter's supported version.

## Affected paths

`web/package.json`, `web/package-lock.json`.

## Constraints

Keep Node 22 typings, existing React and Rollup pins, build scripts, the
offline runtime, and all release checks. The compiler is a development-only
dependency; do not bump the product version or generate release artwork.

## Verification

Clean npm ci, npm run check, npm test (26 passed) and npm run build succeeded
on Node 24.24.0 and 22.24.0. All four generated web/dist files had Git blob
hashes identical to upstream main, so no generated assets need replacement.
The lockfile adds the native compiler's optional platform-specific packages
and otherwise keeps the existing dependency pins. Full hosted Chromium,
Firefox, user-service and release checks are still required.
