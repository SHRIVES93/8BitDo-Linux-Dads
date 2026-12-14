# Prepare the v0.30.1 stable candidate

## Problem

The original v0.30.0 preview predates the stable/nightly distribution work.
Acceptance needs a fixed packaged candidate with matching installation guides,
version metadata and an explicit record of the physical outcomes still needed.
Promotion must not require changing artwork inside an already published tag.

## Decision

Prepare host v0.30.1 as a prerelease candidate with the unchanged plugin 0.1.0
and API 1. Keep the current application behavior and build infrastructure.
Document reference-system acceptance against exact package checksums and a
full source commit, with separate wake, input, display and audio results.

Commit both announcement variants before tagging. The active manifest selects
only the candidate overview and declares no new features. The staged stable
overview can be selected in the release notes after acceptance without moving
the tag or rebuilding any file. Both use the retained infographic master and
built-in image generation; their empty illustrated checklists claim no results.
Use the live release page for current classification in tag-pinned guides.

## Affected paths

- `VERSION`, `CHANGELOG.md`, `README.md`: candidate identity and release scope.
- `docs/release-acceptance-0.30.1.md`, `docs/releases.md`,
  `docs/release-channels.md`, `docs/publishing.md`: acceptance, promotion and
  channel ownership, with all physical observations left unrecorded.
- `docs/getting-started/install.md`, `docs/user-guide.md`, `docs/decky.md`,
  `docs/dependencies.md`, `docs/diagnostics.md`: current host/plugin pairing and
  version-aware setup guidance while preserving historical feature references.
- `docs/README.md`, `docs/development/README.md`: index and ownership links.
- `assets/releases/v0.30.1/`: candidate PNG/caption/manifest and inactive stable
  PNG/caption, including alt text and fixed-tag guide links.

## Constraints

Use the existing eight PR gates and exact-main-commit package builds. Keep
Conventional Commits, this context note and the normal merge-commit process.
Do not change runtime code, package templates, workflows, plugin version or
API version. Preserve v0.30.0 and its files. Once v0.30.1 is published, any
software correction requires a new version.

Candidate publication is not a physical test result. Keep Decky experimental
and unavailable configurations unverified. A stable 0.x selection does not
claim final 1.0 API maturity. Record later acceptance through a focused
documentation PR naming the tested candidate; promotion changes release
metadata and the channel pointer only.

## Verification

- `python3 -B -m unittest discover -s tests -p test_documentation.py -v`:
  both documentation tests passed.
- Existing `check_png` and `check_text` validators passed for both announcement
  PNGs, captions and alt text. Manual visual review confirmed exact versions,
  statuses, requirements, limitations and empty illustrated checklists.
- `git diff --check`: passed before commit.
- Reviewed the diff: no application, package-template, API or workflow changes.
- Commit-context and release-infographic range checks remain required before
  opening the PR; all normal CI gates remain required before merge/publication.
- No candidate hardware, suspend/resume, TV, audio, Decky or Armada acceptance
  was performed. The checklist contains no invented observations or approval.
