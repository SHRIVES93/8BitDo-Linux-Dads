# Prepare preview 0.19.0

## Problem

Users need an identifiable upgrade and rollback point for controller reconnect refresh.

## Decision

Publish a focused preview. Optionally refresh the TV when a selected physical 8BitDo gamepad reconnects, with a login service and explicit desktop controls.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep earlier tags immutable. Physical wake and display tests are separate from package validation.

## Verification

Verified reconnection edges, preview behavior, service failure recovery and the installed CLI. Confirmed the CLI reports 0.19.0.
