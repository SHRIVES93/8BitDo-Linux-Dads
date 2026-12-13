# Pull request checks

## Problem
A contributor can forget the local check or check only the last commit.

## Decision
Check every non-merge commit in the pull request using the base and head SHAs.

## Affected paths
.github/workflows/commit-context.yml invokes tools/change.py.

## Constraints
Requires full Git history. Branch protection controls whether failures block merging.

## Verification
The local range check accepted two documented commits and rejected af0852c
for a missing body. GitHub Actions execution remains unverified.
