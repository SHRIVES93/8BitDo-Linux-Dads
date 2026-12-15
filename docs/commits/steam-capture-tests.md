# Steam screenshot browser tests

## Problem
The mapping now has two keyboard labels and the old test matched both as a single element.

## Decision
Check both labels and the custom letter in the instructions. Scroll each screenshot into view and require successful decoding.

## Affected paths
web/e2e/app.spec.ts

## Constraints
Lazy loading requires scrolling before decoding each image.

## Verification
Confirmed the strict locator failure in Chromium and Firefox CI logs. Updated browser coverage for both engines, pending CI.
