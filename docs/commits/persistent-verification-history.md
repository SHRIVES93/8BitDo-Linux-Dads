# Preserve local hardware observations

## Problem

The setup guide discarded all user-reported outcomes on close. A previous success
could not be distinguished from an untested or changed setup during troubleshooting.

## Decision

Save dated explicit answers privately per exact connection with relevant settings,
app version/source metadata when available, and sanitized environment fingerprints.
Retain corrected and failed observations; mark relevant changes for retesting without
invalidating tests for cosmetic names/colors. Provide a deliberate selected-connection
support export that omits other devices and raw logs and never uploads data.

## Affected paths

`src/button_buddy/verification.py`, setup outcome UI, selected USB diagnostic port,
user/offline guides, and persistence, privacy and callback regression tests.

## Constraints

A process exit or successful command never creates a physical pass. Firmware wake
source remains unproven. Future or damaged history is preserved. Records use private
atomic file writes and a bounded store; source SHA is unknown on older installations.
No existing preferences or formal hardware-report schema is migrated.

## Verification

Six persistence/context/export tests, 12 setup callbacks and 11 diagnostic tests pass.
The full local suite passes: 511 tests, 40 GUI cases skipped without an X display.
CI must run its Xvfb GUI suite and visual capture before merge. Physical controller,
TV/audio behavior, Steam navigation and firmware wake remain untested locally.
