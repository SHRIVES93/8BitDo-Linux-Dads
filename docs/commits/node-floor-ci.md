# Node floor CI

## Problem

Both frontend manifests declare Node 22 or newer but CI only checks Node 24.
A future toolchain change could silently break the declared floor.

## Decision

Use Node 22 and 24 matrices for the browser and Decky build, tests and type
checks. Check generated browser assets and Decky archives on both. Run
Chromium and Firefox on Node 24, and upload only the Node 24 Decky artifact
and browser review evidence to preserve existing names and avoid collisions.

## Affected paths

`.github/workflows/browser.yml`, `.github/workflows/decky.yml`,
`CONTRIBUTING.md`.

## Constraints

The unchanged required bundle depends on the full reusable workflows, including
both matrix legs. Preserve AppImage checks, real user-service test, native and
Python gates, Action pins, the release artifact name and context validation.
No Node runtime is added to the installed app.

## Verification

Local builds, type checks and unit suites passed on Node 22.24.0 and 24.24.0;
the rebuilt browser assets matched upstream and Decky archives verified.
Parsed workflow YAML, checked both matrix values and reviewed the unchanged
bundle dependency and conditional artifact uploads; git diff --check passed.
Hosted matrix, full browser integration and package checks remain required.
