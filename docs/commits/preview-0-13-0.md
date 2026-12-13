# Prepare preview 0.13.0

## Problem

Users need an identifiable upgrade and rollback point for command compatibility.

## Decision

Publish a focused preview. Introduce button-buddy and the io.github.SHRIVES93.ButtonBuddy application ID while preserving 8bitdo-linux.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Compared installed aliases, launcher metadata and settings. Confirmed the CLI reports 0.13.0.
