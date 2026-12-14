# Native package lifecycle

## Problem

CI built native packages and checked source staging/dependency installers, but
never installed the produced package or upgraded an actual earlier native
release. Missing ownership, stale files or user-state loss could escape those
checks.

## Decision

Pin the published v0.30.1 preview's exact Debian, RPM and Arch package hashes and
sizes, obtained from GitHub release metadata. Fetch them with bounded streaming
and expose files only after verification. In the existing disposable distro
jobs, install that previous package, upgrade to the candidate, reinstall and
remove it with real package managers. Check installed CLI execution outside the
checkout, source identity, owned payloads and preserved user settings/scripts.

## Affected paths

.github/workflows/packages.yml, tests/native-baseline.json,
tests/fetch_native_baseline.py, tests/native-package-smoke.sh,
tests/test_native_baseline.py and packaging/README.md.

## Constraints

v0.30.1 remains a preview and no hardware result is inferred. Native lifecycle
requires root plus Docker plus explicit disposable-test opt-in and an expected
commit. The package tests never start or simulate a user manager. Real enabled
service activation, boot/login/resume, downgrade and hardware remain untested
here. Existing distro-image tags remain unchanged; this is not a complete
frozen OS support matrix or repository-signing implementation.

## Verification

Three baseline tests pass for matching size/digest, interrupted/corrupt/oversize
transfers and invalid names/digests; unchecked bytes are removed. The smoke script
passes bash syntax validation and the workflow parses as YAML. Docker is not
installed locally, so all four real distro lifecycle executions must pass CI
before merging. Separately, local source and Debian package builds succeeded and
extraction confirmed the exact source marker and installed acceptance schema.
