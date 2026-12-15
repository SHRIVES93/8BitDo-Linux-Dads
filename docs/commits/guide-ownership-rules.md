# Guide ownership rules

## Problem

Contributors and agents could miss the ownership map and repeat instructions in several places.

## Decision

Use the existing map for writing and review. Route hardware reports to the two existing checklists and preserve a short privacy reminder.

## Affected paths

`AGENTS.md`, `CONTRIBUTING.md` and `.github/PULL_REQUEST_TEMPLATE.md` point to `docs/development/README.md#documentation-owners`.

## Constraints

Keep evidence, report fields and validation commands in their references. Preserve historical notes and generated sources. Software tests cannot award hardware badges.

## Verification

Compared the contributor summary with both report checklists in `docs/hardware-notes.md`. All three documentation tests passed with `python3 -B -m unittest discover -s tests -p test_documentation.py`. No hardware test.
