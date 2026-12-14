# Unsigned CI RPM reinstall

## Problem

Hosted Fedora lifecycle testing successfully installed v0.30.1 and upgraded to
the candidate, then stopped during the direct RPM reinstall because the locally
built package has no OpenPGP signature. DNF's initial install/upgrade already
explicitly allowed these unsigned CI artifacts, but the reinstall did not.

## Decision

Pass --nosignature to the existing rpm --replacepkgs reinstall inside the
disposable-container-only test. Keep payload digest checks, package ownership,
installed source identity and user-state assertions unchanged. Do not alter RPM
configuration or recommend bypassing signatures for a distribution repository.

## Affected paths

tests/native-package-smoke.sh and this context note.

## Constraints

The test still requires root, Docker, explicit disposable-container opt-in and
the expected source SHA. Published package/repository signing remains a separate
capability; GitHub build attestations do not manufacture an RPM signature.

## Verification

PR 36 Linux run 49307603069, Fedora job 151717806404, shows a successful real
previous-package install and candidate upgrade followed by 'does not verify: no
signature' at reinstall. Debian/Ubuntu and Arch native jobs passed in that run.
The upstream rpm(8) manual documents --nosignature separately from --nodigest;
only signature checking is waived for the local test artifact. Bash syntax and
git diff checks pass. Docker is unavailable locally, so the hosted Fedora rerun
must complete the reinstall/removal path before merging.
