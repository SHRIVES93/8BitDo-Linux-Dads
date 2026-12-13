# Separate packaged evidence from earlier scripts

## Problem

The original TV script and receiver indicators do not verify wake support for a packaged release.

## Decision

Freeze features for hardware trials after 0.18.0. List the evidence needed for the candidate and the stable release and keep unknown hardware unverified.

## Affected paths

README.md and docs/releases.md.

## Constraints

Preserve prior observations and distinguish firmware limitations from software regressions.

## Verification

Checked local Markdown paths, the report checklist and the existing hardware observations. Real hardware remains untested on the new build.
