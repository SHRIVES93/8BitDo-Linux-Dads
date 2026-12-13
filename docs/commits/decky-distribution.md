# Decky distribution

## Problem

The optional Decky interface needs a reproducible installable artifact and a merge gate. A separate, non-required workflow could fail while the existing required builds still allow a merge. Players also need to know which host build to install and how the desktop app remains available.

## Decision

Package only the built frontend, adapter and required metadata under one Decky directory, with fixed ZIP metadata and a SHA-256 checksum. Run frontend tests and build through a reusable workflow. Make the existing required source job depend on it and explicitly fail when that dependency does not succeed. Include the plugin in the final checksum bundle and document manual preview installation, user-session prerequisites and hardware validation.

## Affected paths

`packaging/decky` contains the builder, verifier and package boundary tests. `.github/workflows/decky.yml` builds the artifact; `.github/workflows/packages.yml` gates the source job and includes the ZIP in the release checksum manifest. `docs/decky.md`, the guide indexes, README, packaging guide and unreleased changelog describe the supported workflow.

## Constraints

Keep existing required check names and merge policy. Do not distribute dependencies, caches, tests or arbitrary files. Keep Decky optional and unprivileged, preserve independent host services, and require host API version 1. No claim of Plugin Store acceptance, physical controller validation or newly implemented CEC/wake hardware capabilities.

## Verification

`python3 -B -m unittest discover -s packaging/decky -p 'test_*.py' -v` passed four tests covering deterministic bytes, exact archive contents, checksum/corruption detection, rejected root/symlink inputs and preservation of a previous artifact when a build input is missing. `bash packaging/decky/build.sh` completed a clean locked install, 11 frontend tests, strict TypeScript checking and the real plugin ZIP. The verifier accepted its checksum and a second packaging run produced identical bytes. `bash -n packaging/decky/build.sh`, `git diff --check`, workflow YAML parsing and 67 local documentation link checks passed. Physical Steam/Decky and controller validation is unavailable in this environment.
