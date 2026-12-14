# Release channels

## Problem

Users need installation commands that stay current without confusing experimental development snapshots with deliberately approved stable releases. GitHub's Latest endpoint excludes prereleases, and the project has no stable release yet. Replacing a versioned archive would also invalidate source-package checksums, while publishing successive nightly native packages under the current fixed numeric version would give different code the same package identity.

## Decision

Add a dedicated channel publisher that reuses successful Linux and AppImage artifacts for one exact main commit. Publish complete, verified nightly snapshots with fixed tags, source/home and AppImage installers, the matching Decky ZIP, checksums and provenance. Advance only the annotated nightly-latest pointer after publication. Sync stable-latest only to an already-published, explicitly approved full release whose payloads match CI, and align GitHub's stable Latest selection. Keep existing version tags and assets fixed. Provide copy/paste commands using a fresh shallow checkout of the selected alias and print its locally resolved release metadata before installation.

## Affected paths

The Release channels workflow schedules and serializes publication with narrowly scoped write permissions. tools/publish_channels.py owns artifact validation, snapshot publication and pointer updates; tests/test_release_channels.py exercises its failure boundaries with a fake GitHub transport. docs/release-channels.md owns user commands and channel semantics. README.md, the guides index, installation and Decky guides link to it. docs/publishing.md describes maintainer operation and docs/releases.md retains release acceptance and rollback ownership. The development documentation map records those owners.

## Constraints

Do not turn v0.30.0 or any other preview into stable automatically, invent physical-testing evidence, modify fixed release bytes, publish native nightly packages/AUR recipes with reused versions, or run artifact code with a publishing token. Retain the existing eight PR checks and both main build workflows. Publish only from trusted main code; retain all queued channel requests and reject backward pointer moves. Missing or expired build artifacts block publication. The user authorized separate nightly/stable channels and publication; distribution infrastructure does not change VERSION or add an application feature. Nightly announcements reuse the current version's reviewed preview cards with URLs pinned to the fixed nightly tag.

## Verification

All 20 local publisher tests passed, exercising complete publication, dry runs, unchanged snapshots, missing build gates, checksum and source/API mismatches, unsafe archive members, incomplete uploads, stale pointers, substituted same-version AppImages, expired stable-build evidence, and refusing preview promotion. The payload parser also checked the real v0.30.0 release files without executing their code. Both documentation path tests passed. Both outer and inner Bash installation blocks passed syntax checks, and a fake installer confirmed their stdin remains available for prompts. Workflow YAML, trusted checkout and non-canceling queued concurrency were reviewed against current GitHub documentation. Required PR and exact-main CI must pass before merge and first publication; physical hardware testing remains outside this infrastructure change.
