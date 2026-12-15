# Shared field validation

## Problem

Release instructions mixed the requirements for approval with a walkthrough for a single build.

## Decision

Collect the field checks in docs/releases.md and link them from publishing and contributor guides. Reviewers can record evidence against the exact build they tried.

## Affected paths

- `docs/acceptance/README.md`
- `docs/development/README.md`
- `docs/flatpak.md`
- `docs/publishing.md`
- `docs/release-acceptance-0.30.1.md`
- `docs/release-channels.md`
- `docs/releases.md`
- `docs/roadmap.md`
- `docs/session-notes.md`

## Constraints

Keep separate trials, failure reporting and stable promotion criteria. Leave release artifacts and historic commit notes intact.

## Verification

`python3 -B -m unittest discover -s tests -p test_documentation.py` passed all 3 tests. No hardware tests were run.
