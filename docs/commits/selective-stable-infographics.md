# Selective stable infographics

## Problem

The previous policy required artwork for every feature, preview, nightly
snapshot and version bump. It created unnecessary image work and tied
software publication to announcement assets.

## Decision

Limit new graphics to relevant instructional documentation and fully tested
features after stable channel promotion. Prefer reuse and one consolidated
overview. Validate existing release manifests and optional feature cards
without requiring manifests for version changes. Remove artwork processing
from channel publication; use text nightly notes and separate stable
announcement documentation commits.

## Affected paths

Contributor and agent instructions, PR template, infographic guide and
manifest example, publishing and candidate acceptance guides,
`tools/release_infographics.py`, `tools/publish_channels.py` and their
regression tests.

## Constraints

Preserve existing artwork, historical manifests and fixed release tags.
No image generation in this change. Keep all software artifact, checksum,
plugin pairing, commit identity, build and human acceptance gates intact.
Do not modify packaged bytes after stable acceptance.

## Verification

Reviewed the policy and changes against the existing main-branch release
and channel code. Regression tests cover version changes without art,
consolidated overview cards, duplicate feature cards, tracked artwork
validation, and nightly/stable publication with no artwork in the archive.
Run `python3 -B -m unittest discover -s tests -p 'test_release_infographics.py'`
and `python3 -B -m unittest discover -s tests -p 'test_release_channels.py'`,
plus the required commit context and build checks in CI. Local execution
was unavailable through the GitHub connector; CI results are pending.
No physical hardware behavior changes.
