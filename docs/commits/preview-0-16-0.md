# Prepare preview 0.16.0

## Problem

Users need an identifiable upgrade and rollback point for portable setup.

## Decision

Publish a focused preview. Offer an x86-64 AppImage installer and a separate Wayland Flatpak checklist for use with the host utility.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Ran the dispatcher and metadata tests. Confirmed the CLI reports 0.16.0.
