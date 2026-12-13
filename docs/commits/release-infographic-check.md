# Release infographic check

## Problem

Contributor instructions alone cannot catch a missing release graphic before
a version update merges. A release also needs a complete feature list and
usable captions, rather than references to uncommitted files or the blank master.

## Decision

Add a standard-library validator to the existing required `check` job. Inspect
the exact proposed Git tree and require a manifest for new versions introduced
by ordinary commits or a merge resolution. Require one overview and one card
per declared feature, safe tracked PNG/Markdown paths, useful text and the
shared template ID. Reject unfinished example text and unchanged master images.
Keep design fidelity, factual claims and feature-list completeness in review.

## Affected paths

- `tools/release_infographics.py`: exact-revision manifest and export validation.
- `tests/test_release_infographics.py`: isolated Git-history regression cases.
- `.github/workflows/commit-context.yml`: run validation inside required `check`.
- `.github/PULL_REQUEST_TEMPLATE.md`, `CONTRIBUTING.md`,
  `docs/development/release-infographics.md`, `docs/publishing.md`: check command,
  minimum requirements and the boundary between automated and visual review.

## Constraints

Do not add a paid image API, publish releases or change application behavior.
Keep the existing merge requirements and all package jobs. Do not require
historical graphics for unchanged versions, whitespace-only VERSION edits,
stale documentation branches or imports of an existing main-branch release.
The template must exist at the actual PR head; older branches need current main.
Normal Markdown links and keyboard labels remain valid caption text.

## Verification

- `python3 -B -m unittest discover -s tests -p 'test_release_infographics.py' -v`:
  all 29 tests passed. Cases cover missing manifests/cards, template placeholders,
  path confinement, PNG framing, symlinks, untracked/worktree-only files,
  unchanged masters, exact-tip selection and merge-only version changes.
- `python3 tools/release_infographics.py check origin/main..HEAD`: passed for the
  introduction without requiring a graphic for existing version 0.29.0.
- `git diff --check`: passed.
- Independent review findings for unfinished alt text and merge-only VERSION
  changes were fixed and covered by regression tests.
- No physical hardware tests apply; package and portable builds remain required
  by the repository's existing CI rules.
