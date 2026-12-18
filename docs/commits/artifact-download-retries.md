# Artifact download retries

## Problem

Source packages, native builds and attestation jobs depend on downloads that
can hit rate limits. The release pipeline also depends on the integrity of
the downloaded files.

## Decision

Pin actions/download-artifact to v8.0.2 at all four download steps. It
respects retry timing on HTTP 429 and treats a digest mismatch as an error.

## Affected paths

The package, bundle and attest jobs in `.github/workflows/packages.yml` and
the attest job in `.github/workflows/portable.yml`.

## Constraints

Keep the ZIP uploads, existing archive extraction, merged package pattern,
output paths and attestation permissions.

## Verification

Parsed both workflows with PyYAML and verified that only the four action
revisions changed. The original PR passed Linux packages and Setup AppImage.
The rebased workflows still need hosted checks.
