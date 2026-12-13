# Publish extended family

## Problem

Players need one current package while maintainers need reproducible intermediate versions.

## Decision

Pin each source tag to its tested revision and verify the reviewed artifacts before and after publishing.

## Affected paths

Only the release/v0.27.0 branch, its one-time publishing workflow and this note.

## Constraints

Reject existing tags, unexpected ancestry, version or digest mismatches. Keep this build in preview.

## Verification

All eight PR checks and 122 automated tests passed. Validated each checkpoint locally, the YAML and shell, source and package contents, and all eleven asset digests.
