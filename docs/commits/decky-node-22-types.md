# Decky Node 22 types

## Problem

Decky pins an older Node 22 declaration package. Dependabot PR #41 proposes
Node 26 declarations even though the supported build runtime starts at 22.

## Decision

Align Decky's exact @types/node pin with the latest 22.x version already used
by the browser, 22.20.8. Regenerate the lockfile without changing TypeScript,
the Decky adapter, or the minimum Node version.

## Affected paths

`plugins/decky/package.json`, `plugins/decky/package-lock.json`.

## Constraints

Retain TypeScript 5.9.3 and the existing Rollup pipeline. Do not imply that
typing a newer Node API makes it available on the declared runtime floor.

## Verification

On Node 24.24.0 and 22.24.0, clean npm ci, npm test (22 passed), typecheck
and Rollup build succeeded. The four Python Decky archive tests passed;
packaging and checksum verification succeeded, including via the full build
script on Node 22. The lockfile keeps undici-types 6.21.0. Physical Game Mode
and controller validation were not performed.
