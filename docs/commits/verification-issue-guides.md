# Generate guides from controller verification issues

## Problem

A contributor needs instructions before submitting results, including for a controller that has no published guide. A local preview command alone requires a checkout and prior observations.

## Decision

Add a short verification form and matching fields to the existing configuration report. On issue creation, edits and reopening, generate a Markdown guide in the workflow summary and a downloadable artifact identified by issue number. Explain how to find it from the controller pages.

## Affected paths

- `.github/ISSUE_TEMPLATE/device-verification.yml` and `.github/ISSUE_TEMPLATE/controller-report.md`
- `.github/workflows/controller-guide.yml`
- `docs/controllers/README.md` and `docs/controllers/pro3.md`
- `tests/test_controller_guide.py`

## Constraints

Run only the checked-in generator with read-only repository access. Treat issue fields as data and leave the compatibility catalog and issue thread unchanged. A whole-build report can omit the controller fields. The issue trigger runs from the default branch after merge.

## Verification

All ten guide tests passed. Parsed both YAML files and ran the workflow shell step locally with simulated opening, editing and reopening events. Checked that the summary matched the download, private details stayed out and a blank model produced no artifact. The offline hardware table check passed. No live verification issue was created.
