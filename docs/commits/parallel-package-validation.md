# Parallel package validation

## Problem

The native host tests and all distro builds waited for the optional Decky frontend build. A plugin failure prevented unrelated host feedback even though both products already have separate validation.

## Decision

Run the source and Decky jobs independently. Move the explicit combined success gate to the already-required bundle job, which waits for both native packaging and Decky and fails on any failed, cancelled or skipped dependency before collecting release artifacts.

## Affected paths

`.github/workflows/packages.yml` changes job dependencies and the bundle precondition. `packaging/README.md` documents the preserved merge gate and earlier independent feedback.

## Constraints

Keep every existing required build, artifact and checksum. A failed or skipped Decky job must still block the merge through the required bundle check. No branch bypass, test removal, version change or release announcement is introduced.

## Verification

Parsed the workflow with PyYAML and executed its actual gate command against seven pairs of native/Decky results: both successful passed; failure, skipped and cancelled on either side failed. Verified source has no Decky dependency and bundle uses `always()` with both dependencies. `git diff --check` passed. Full package execution is validated by the PR workflows after integration.
