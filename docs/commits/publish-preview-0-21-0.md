# Publish preview 0 21 0

## Problem

Players need installable packages for the new Xbox trigger and a way to verify their downloads.

## Decision

Publish the exact artifacts from the successful PR #8 checks as a prerelease. Validate the three run IDs, commit ancestry and all eleven file digests before publication and check the published release again.

## Affected paths

The release/v0.21.0 branch contains .github/workflows/publish-0-21-0.yml and this note.

## Constraints

Use only the reviewed revision. Refuse to replace an existing tag or mark this preview as latest. Keep the one-time publishing job off main.

## Verification

All eight checks and 111 tests passed. Verified archive digests, all 183 source files, native package contents, AUR source hashes and the source RPM. Validated the workflow YAML and shell syntax.
