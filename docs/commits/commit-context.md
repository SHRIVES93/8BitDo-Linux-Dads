# Commit context

## Problem
A subject alone rarely explains what a future edit must preserve.

## Decision
Generate a structured note and locate it by its addition in Git. This avoids
embedding a commit's own hash in its contents.

## Affected paths
AGENTS.md, CONTRIBUTING.md and tools/change.py (main and check).

## Constraints
Use Python's standard library. Skip merge commits and keep atomicity under human review.

## Verification
Ran the generator for this note. No controller or display behavior changed.
