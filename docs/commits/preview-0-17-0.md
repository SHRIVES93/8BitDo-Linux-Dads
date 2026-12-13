# Prepare preview 0.17.0

## Problem

Users need an identifiable upgrade and rollback point for home upgrade recovery.

## Decision

Publish a focused preview. Stage home updates, back up settings and recover the previous installation if activation fails.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Ran nine home recovery tests in isolated directories. Confirmed the CLI reports 0.17.0.
