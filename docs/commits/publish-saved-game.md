# Publish Saved Game

## Problem

Players need the same startup repair code and installation files verified by the pull request checks.

## Decision

Pin the publication job to the tested revision and run IDs. Check all asset digests before publishing the preview and compare them again afterward.

## Affected paths

The release/v0.28.0 branch, its publication workflow and this note.

## Constraints

Leave main and existing releases unchanged. Stop on tag conflicts or a mismatch in ancestry, version, checks or files.

## Verification

All eight checks and 135 tests passed. Compared the source to the tested commit, checked native package contents and the AppImage module, verified the manifests and checked workflow YAML and shell syntax. Real hardware trials are pending.
