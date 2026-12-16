# Check the selected finish through the local service

## Problem

The integration test expected the Rare edition photo on a standalone
card before anyone searched for it or selected a finish.

## Decision

Check for one Ultimate 3-mode model, filter to the two verified models
and find Rare by edition. Select the finish explicitly. Verify the saved
edition, image and model badge after a reload.

## Affected paths

`web/e2e/real-transport.spec.ts` uses the existing local service fixture.

## Constraints

Retain authentication, navigation and persistence checks. No hardware
changes are required or allowed by the test server.

## Verification

Both browsers passed the new fixture-based registration and edit tests.
The initial real-service runs stopped at the obsolete photo assertion.
The revised integration check runs in Chromium and Firefox in Linux CI.
