# Record the packaged reconnect result

## Problem

The reconnect guide still said the packaged watcher needed its first physical trial after the owner installed v0.19.0 and reported success.

## Decision

Update the compatibility matrix and link a dated field observation from the reconnect guide. Record the successful installation and automatic TV refresh while retaining unknown outcomes.

## Affected paths

docs/hardware-notes.md and docs/reconnect.md.

## Constraints

Keep historical decision notes and release tags unchanged. Do not infer controller firmware, reboot persistence, audio results or journal-confirmed system wake from the owner's confirmation.

## Verification

Reviewed the owner's confirmation following the v0.19.0 install and enable instructions. Changed Markdown links resolve and git diff --check passes. This documentation change needs no new runtime tests.
