# Hardware field reports

## Problem

A 2.4 GHz receiver can reconnect while its PC stays suspended. The TV may remain blank after Linux resumes. Contributors need a repeatable way to report each result and distinguish the original personal scripts from packaged builds.

## Decision

Publish the existing CachyOS observations separately from new test reports. Give contributors an offline JSON template, validation and Markdown output. Record two trials independently. Require specific journal timing categories for PC wake and preserve uncertainty when the evidence is incomplete.

## Affected paths

- `tools/hardware.py` creates drafts, validates reports and renders the table.
- `docs/hardware-notes.md` includes the reference matrix, procedure and privacy guidance.
- `tests/test_hardware.py` exercises the schema, output and failure paths with synthetic reports.

## Constraints

Read no personal logs or hardware identifiers automatically. Reject unexpected fields and common address formats. Ask contributors to review every product label manually. A well-formed report does not establish universal compatibility.

## Verification

All seven cases in `python3 -B -m unittest discover -s tests -p test_hardware.py` passed. The full local discovery run found 49 tests with 43 passing and six skipped. No physical suspend, controller, audio or TV checks were run.
