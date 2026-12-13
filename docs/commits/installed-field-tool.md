# Collect reports from an installed copy

## Problem

The original checklist command required a checkout, even for players using native packages.

## Decision

Expose new, check and matrix under button-buddy hardware. The standalone source entry uses exactly the same parser and report schema.

## Affected paths

src/button_buddy/hardware.py, CLI registration, tools/hardware.py, hardware and staging tests, README and hardware notes.

## Constraints

Create drafts with private permissions and refuse to overwrite an existing file. Keep reporting offline.

## Verification

Seven field tests and the native staging test passed. The packaged command created a private report with the installed version. No hardware outcomes were inferred.
