# Historical context

## Problem
Most early commits lack a body explaining the benefit.

## Decision
Index reconstructed messages by original SHA so existing references remain usable.

## Affected paths
docs/history/*.md and AGENTS.md.

## Constraints
Treat inferred intent as provisional. Consult the diff for actual behavior.

## Verification
Matched 23 chronological entries to 23 revisions through ad1d57a and generated paths from Git.
