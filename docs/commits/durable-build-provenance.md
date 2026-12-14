# Durable build provenance

## Problem

Stable synchronization depended exclusively on retained Actions archives. Their
expiration could prevent accepting unchanged, physically tested candidate bytes.
Unsigned release checksums alone cannot establish which workflow built a file.

## Decision

Add isolated main-push attestation jobs after tested Linux/AppImage artifacts.
Pin the new signing/download actions to verified upstream commits. Keep build
jobs read-only and never execute application code in the signing jobs. On missing
or expired CI archives only, verify every release payload with gh against the
canonical repository, expected workflow, exact source/signer SHA, main ref and
GitHub-hosted runner. Preserve exact push-run and human acceptance requirements.
Available-download integrity failures never choose this fallback.

## Affected paths

.github/workflows/packages.yml, portable.yml and channels.yml;
tools/publish_channels.py; tests/test_release_channels.py; docs/publishing.md.

## Constraints

No release or acceptance is created. Existing unsigned candidates still require
retained CI bytes. Provenance is a workflow identity claim, not hardware proof.
Registry or CLI verification failures fail closed. The local gh 2.46.0 lacks
attestation support, so real Sigstore signing/verification awaits the main-push
workflow; do not report the mock transport as a cryptographic integration test.

## Verification

30 publisher tests pass, including expired CI with valid simulated provenance,
missing/wrong-byte/wrong-workflow/wrong-source rejection, no fallback on corrupted
CI evidence, enforced gh CLI identity arguments, unsupported-CLI failure and
real local HTTP download negotiation. Upstream actions/attest v4 and download
v7 commit refs were read through GitHub; CLI policy flags match its official
manual. Workflow structure was reviewed for main-only isolated signing rights.
