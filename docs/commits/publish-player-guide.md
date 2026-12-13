# Publish the Player’s Guide preview

## Problem

Players need installable builds with the new offline interface and a walkthrough that matches the release.

## Decision

Use the tested artifacts from PR 16. Pin the revision, all three CI runs and all eleven file hashes. Link to the illustrated guide at the release tag.

## Affected paths

The publishing workflow and this note on release/v0.29.0.

## Constraints

Stop on conflicting tags or mismatched ancestry, checks, versions or files. Keep the release workflow separate from main. Mark the unsigned build as a preview.

## Verification

All eight checks and 137 tests passed. Compared all 235 source files against Git. Verified the checksums, native package modules, guide, screenshots, AUR recipe and source RPM. Compared the Setup AppImage guide files and validated the workflow YAML and shell syntax. Hardware checks are pending.
