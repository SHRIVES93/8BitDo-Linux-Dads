# Prepare preview 0.14.0

## Problem

Users need an identifiable upgrade and rollback point for guided setup.

## Decision

Publish a focused preview. Walk through dependencies, controller connection, TV recovery and Steam with a skippable Setup tab.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Verified detection and dismissal using temporary settings. Confirmed the CLI reports 0.14.0.
