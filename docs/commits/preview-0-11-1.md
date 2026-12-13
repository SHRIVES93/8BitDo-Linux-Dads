# Prepare preview 0.11.1

## Problem

Users need an identifiable upgrade and rollback point for installer safeguards.

## Decision

Publish a focused preview. Reject conflicting feature flags before downloading packages and complete the history index.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Verified all 34 historical notes and ran the local test suite. Confirmed the CLI reports 0.11.1.
