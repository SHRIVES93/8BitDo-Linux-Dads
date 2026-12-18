# Decky react types and tslib

## Problem

The Decky plugin pins old React declarations and TypeScript helpers. Its
React DOM declarations require a compatible React type package.

## Decision

Update the paired React declarations to 19.3.3 and 19.3.0 and tslib to
2.9.1. Keep their versions, URLs and integrity values in sync with the
lockfile.

## Affected paths

The dependency pins in `plugins/decky/package.json` and
`plugins/decky/package-lock.json`.

## Constraints

Retain TypeScript 5.9.3 for the Rollup adapter and Node 22 type definitions
for the supported build floor. Keep the browser project independent.

## Verification

On Node 24, npm ci, all 22 unit tests, type checking and the Rollup build
passed. The four packaging tests, `bash packaging/decky/build.sh` and
archive verification also passed. Game Mode was not exercised.
