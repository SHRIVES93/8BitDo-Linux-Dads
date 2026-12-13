# Publish verified 020

## Problem

The merged preview needs the same artifacts that passed review on pull request 7.

## Decision

Use a release-only branch job with fixed run IDs, a fixed target commit and eleven expected digests. Compare all files on the draft and published preview. Never run code from an artifact.

## Affected paths

.github/workflows/publish-0-20-0.yml on release/v0.20.0 only.

## Constraints

Keep main and the build workflows unchanged. Refuse to replace an existing tag. The target must be part of main and all three runs must have passed.

## Verification

Validated workflow YAML and Bash syntax. Verified the downloaded native and portable digests, package contents, 178 tracked files and all eight required checks. Publication is verified during the job.
