# Complete the original commit index

## Problem

Six commits reached main after the initial history snapshot and before per-change notes became standard.

## Decision

Record their full IDs, inferred intent and original paths. Point contributors to the 34 legacy notes.

## Affected paths

AGENTS.md and six new files under docs/history/.

## Constraints

Keep published commits and release tags unchanged.

## Verification

Compared the first 34 commit IDs to the history filenames. The four subsequent notes passed python3 tools/change.py check 0eb7455..HEAD.
