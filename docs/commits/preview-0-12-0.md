# Prepare preview 0.12.0

## Problem

Users need an identifiable upgrade and rollback point for modular desktop.

## Decision

Publish a focused preview. Share Python package staging, split the desktop panels and separate Steam selection from the session listener.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Ran the staged command and Steam regression tests. Confirmed the CLI reports 0.12.0.
