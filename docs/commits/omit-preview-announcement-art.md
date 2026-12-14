# Omit preview announcement art

## Problem

The v0.31.1 preview overview was prepared under the earlier policy before the
user limited new graphics to useful documentation and fully tested stable
feature announcements. Shipping it with this maintenance preview would
contradict the updated preference and PR #31's merged policy.

## Decision

Remove the three unshipped v0.31.1 artwork files and update the current
changelog to describe text release notes. Keep the software version, guided
wake corrections, scaling work and real Tk screenshot evidence. Preserve
historical release files and commit notes; this follow-up records the changed
decision without rewriting reviewed commits or published tags.

## Affected paths

- `assets/releases/v0.31.1/manifest.json`, `release.md` and `release.png`:
  remove the unshipped preview announcement assets.
- `CHANGELOG.md`: make the v0.31.1 announcement description match the policy.

## Constraints

Do not remove earlier published artwork, alter software behavior, generate
replacement images or require a new illustration for this fix-only release.
Keep CI's real rendered screenshots as separate review evidence. Preserve
all build, checksum and physical acceptance gates.

## Verification

- Reviewed PR #31 at `0ed79eade59966bdd3ae00124b575063936616d3`; all eight
  checks passed before it merged as `4e7b51cf4cd4410e39f8ff02ccec56e92a1bd82b`.
- Merged the updated main into this branch without conflicts before removing
  the manifest, so validation and channel publication accept text previews.
- `python3 -B -m unittest tests.test_release_infographics tests.test_release_channels -q`:
  all 52 tests passed.
- Commit-context range validation passed; the artwork check validated the
  three historical manifests without requiring a v0.31.1 manifest.
- No published release or hardware setting is changed.
