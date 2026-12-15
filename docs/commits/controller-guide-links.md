# Keep controller guide links working after the repository move

## Problem

The repository moved to `SHRIVES93/pudgypad` during development. New guide drafts, photos and issue templates would have depended on redirects. The form’s introductory hint also disappears from a submitted issue.

## Decision

Target the renamed repository in controller resources and generated links. Keep a guide lookup link in the form’s editable notes so contributors can find the run again. Separate requesting instructions from sharing test results.

## Affected paths

- `.github/ISSUE_TEMPLATE/controller-report.md` and `.github/ISSUE_TEMPLATE/device-verification.yml`
- `docs/controllers/README.md` and `docs/controllers/pro3.md`
- `tools/controller_guide.py`, `tools/templates/controller-*.md` and `tests/test_controller_guide.py`

## Constraints

Keep the application commands and virtual device name from this branch. The repository move does not change hardware evidence.

## Verification

All ten generator tests and the hardware documentation check passed. Parsed both form and workflow YAML files and repeated four simulated event checks. Verified the two PNG blob hashes on the renamed repository against the local files.
