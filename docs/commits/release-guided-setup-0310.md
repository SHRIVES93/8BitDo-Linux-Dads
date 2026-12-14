# Release guided setup 0310

## Problem

The published v0.30.1 candidate cannot be changed to deliver the newly
implemented controller/wake wizard or TV zoom. Users need a distinct fixed
preview with current installation instructions, matching feature artwork and
clear separation between automated results and physical compatibility.

## Decision

Prepare v0.31.0, Setup from the couch, retaining plugin 0.1.0 and host API 1.
Update current guides and release references while retaining the earlier
candidate's own acceptance record. Ship an overview plus guided-USB-wake and
TV-mode cards using the retained release-feature-v1 master and built-in image
generation. Each caption records exact copy, requirements, alt text, sources
and pending physical tests. Declare both features in the release manifest.

## Affected paths

VERSION, CHANGELOG.md and README.md identify the new preview. Current user,
installation, Decky, dependency and release guides describe its host pairing,
new system helper and first-use authorization. The guide index links directly
to per-device wake controls. assets/releases/v0.31.0 contains the three PNGs,
plain-text captions and manifest. No previously published asset is replaced.

## Constraints

Keep the backend and GUI implementation in their preceding atomic commits.
The TV zoom feature arrived through the independently reviewed PR #28.
Preserve all eight PR gates and exact-main package builds, immutable release
tags, plugin/API versions, and the stable/nightly channel distinction. Publish
this release as preview only after successful builds and artifact validation.
Do not create stable-latest, claim store acceptance, or infer hardware results
from mocks or CI. The existing v0.30.1 acceptance checklist applies only to
that older build.

## Verification

The full local Python suite ran 376 tests: 352 passed and 24 skipped because
their required display or environment was unavailable. Required CI must run
the real-Tk tests under Xvfb and all native/AppImage/Decky builds before merge.
The focused backend security review and native staging tests are documented
in the implementation notes. Both documentation-link tests passed as part
of the full suite; hardware_docs.py check and git diff --check passed.

All three PNGs passed the release validator's framing/dimension checks.
Visual inspection confirmed version, preview status, exact actions, mascot,
readability and explicit physical-testing limits. The commit-context and
release-infographic range checks remain mandatory after this commit.
No live polkit dialog, controller wake, reboot persistence, TV, audio, Steam,
Decky, Armada or physical couch-readability test was performed here.
