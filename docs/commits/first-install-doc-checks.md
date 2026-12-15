# First install doc checks

## Problem

An otherwise valid link can lead new readers to instructions for a superseded interface.

## Decision

Make first-install guidance part of contributor and agent instructions. Run the documentation checks on the active guides and flag stale launch commands and hard-coded links to other versions of setup.

## Affected paths

- `.github/PULL_REQUEST_TEMPLATE.md`
- `AGENTS.md`
- `CONTRIBUTING.md`
- `tests/test_documentation.py`

## Constraints

Exclude history and commit notes. Allow version identifiers in hardware evidence and fixed build references in release review.

## Verification

`python3 -B -m unittest discover -s tests -p test_documentation.py` passed all 4 tests. Temporary fixtures confirmed both stale patterns fail and a relative link with a build ID in the evidence passes. No hardware tests were run.
