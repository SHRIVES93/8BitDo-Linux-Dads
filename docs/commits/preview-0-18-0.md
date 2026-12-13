# Prepare preview 0.18.0

## Problem

Users need an identifiable upgrade and rollback point for hardware field reports.

## Decision

Publish a focused preview. Create and validate private two-cycle reports that distinguish receiver connection, PC wake, TV recovery and audio.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Ran the hardware validator and package staging tests. Confirmed the CLI reports 0.18.0.
