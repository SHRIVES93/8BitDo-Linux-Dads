# Reject conflicting installer choices

## Problem

The last feature flag silently won, which could fetch unrequested packages. A healthy user manager was also queried twice.

## Decision

Check feature selection once before any downloads. Repeat the service availability check only if systemctl was initially absent.

## Affected paths

install.sh and tests/dependencies-smoke.sh

## Constraints

The default feature selection and the read-only preview must remain intact.

## Verification

Both scripts passed bash -n. Local unittest discovery passed 36 tests with six Linux-only skips. Added an isolated Linux check that conflicting flags fail before touching the service.
