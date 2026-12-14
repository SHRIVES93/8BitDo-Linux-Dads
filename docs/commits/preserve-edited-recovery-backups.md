# Preserve edited recovery backups

## Problem

Committed/restored recovery checked backup directory identity but recursively
deleted its contents without checking the saved file identities. A user note
added to the saved application after an interrupted cleanup was silently lost.

## Decision

Validate all saved originals and identified replacements before any cleanup,
then recheck each store before deleting it. Refuse edited or unrecognized
contents while preserving the journal and live app. Journal staged-directory
identity before its atomic rename so an abrupt kill at that boundary still
leaves known contents that can be safely recovered and cleaned.

## Affected paths

packaging/home.py (prepare, verify_cleanup and finish),
tests/test_home_recovery.py and docs/home-recovery.md.

## Constraints

Preserve legacy untracked backups and existing listener/settings behavior.
Do not interpret a partial recursive deletion as permission to delete unexpected
contents: ambiguous remnants require manual review. No automatic discard or
new approval mechanism is added. Filesystem/hardware power-cut limits remain.

## Verification

The existing fixture reproduced silent deletion after phase-committed before
the fix. All 29 home-recovery tests now pass, including real subprocess exits
at committed and restored boundaries followed by a new note in the saved
original or replacement. Recovery refuses cleanup, retains every backup and
the journal, leaves live files/service alone, then succeeds after the test
simulates review by restoring the exact expected contents. Existing abrupt
staging, rollback, cleanup, fsync-failure and legacy-backup tests also pass.
