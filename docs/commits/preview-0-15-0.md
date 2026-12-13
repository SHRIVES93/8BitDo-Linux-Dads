# Prepare preview 0.15.0

## Problem

Users need an identifiable upgrade and rollback point for compatibility checks.

## Decision

Publish a focused preview. Check desktop support, receiver input and duplicate Steam hooks in Setup or with button-buddy doctor.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Ran local diagnostic and setup tests with simulated sessions. Confirmed the CLI reports 0.15.0.
