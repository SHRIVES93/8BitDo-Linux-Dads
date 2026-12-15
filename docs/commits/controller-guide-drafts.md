# Draft a guide for a controller and connection

## Problem

A new device needs repeatable setup steps before its owner can collect evidence. Copying a similar controller’s guide can carry over an incorrect photo, shortcut or wake claim.

## Decision

Render a Markdown draft from the controller model and connection in a GitHub issue or a validated local hardware report. Use the catalog for photos and manufacturer references. Reuse an existing guide only for its registered model and connection. Give unfamiliar devices connection-specific instructions and a prompt for sources.

## Affected paths

- `tools/controller_guide.py` and `tools/templates/controller-*.md`
- `docs/controllers/README.md`
- `tests/test_controller_guide.py`

## Constraints

No automatic verification, issue attachment downloads or writes to the catalog. Drafts start with untested outcomes. Unrelated fields stay out of the output. The local report format stays unchanged.

## Verification

Nine new CLI tests, 17 hardware tests and eight catalog tests passed. Rendered all 30 catalog names across three connections to check picture selection, portable links, the checklist and Pro 3 shortcut isolation. `python3 tools/hardware_docs.py check` passed.
