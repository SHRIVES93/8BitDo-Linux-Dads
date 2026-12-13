# Preserve trigger

## Problem

Repeating setup could silently replace a deliberate reconnect trigger after review.

## Decision

Reuse the existing trigger and verify the preference snapshot again before applying changes.

## Affected paths

Setup plan, desktop results, setup guides, tests, version and changelog.

## Constraints

New installations default to Xbox. Reject automatic activation of a saved HDMI mode cycle. Continue backing up settings before changes.

## Verification

All 19 quick setup tests passed, including a receiver without Guide, a changed delay and an inactive listener with a saved resolution switch.
