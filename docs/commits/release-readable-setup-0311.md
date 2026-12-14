# Release readable setup 0311

## Problem

Published v0.31.0 cannot be replaced with corrected bytes. Its existing zoom
manager and guided setup still leave small table headings and an unclear next
action when USB wake is off. People need a fixed, identifiable preview to test
those corrections without ambiguous version tags or stale installation links.

## Decision

Prepare host v0.31.1 as a patch preview, retaining optional Decky plugin 0.1.0
and host API 1. Update the current download instructions and changelog together.
Add one release overview from the established infographic master with an empty
new-feature list: this version repairs the existing scaling and setup paths.
Keep the image and caption candid about the need for physical wake testing.
Publish only after the reviewed merge commit passes the existing build gates,
its real Tk screenshots have been reviewed, and its downloadable assets and
checksums have been verified against that exact source commit.

## Affected paths

- `VERSION`, `CHANGELOG.md` and `README.md`: current patch preview and behavior.
- `docs/decky.md`, `docs/getting-started/install.md` and `docs/releases.md`:
  matching host downloads, installation choice and release validation scope.
- `assets/releases/v0.31.1/`: overview image, plain-text copy and manifest.

## Constraints

- Existing tags, release assets and historical acceptance records stay fixed.
- No stable promotion, marketplace submission, plugin version/API change or
  claim that simulated devices prove physical hardware compatibility.
- Keep the existing native, source and AppImage installation choices. A native
  package upgrade does not require uninstalling working settings first.
- The operating system still controls administrator prompts and window chrome.

## Verification

- Reviewed the exported overview against the final button labels, preview
  status, scoped USB wake behavior and hardware requirements.
- The manifest declares host 0.31.1, the existing template and one release
  card; all current installation examples target the same fixed version.
- Commit-context and release-infographic range validation run before opening
  the PR. Required CI, visual review, exact-main artifact provenance and asset
  checks are release gates recorded in the PR and published release notes.
- Physical USB wake, authorization, reboot persistence, TV/audio recovery and
  couch viewing remain for the user's packaged-build test.
