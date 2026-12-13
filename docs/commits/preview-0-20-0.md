# Preview 0 20 0

## Problem

The added Quick setup workflow needs its own version so testers can distinguish it from the 0.19.0 reconnect test.

## Decision

Prepare the 0.20.0 preview, update the installation examples and put the recent release rows back inside the release matrix.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep release publication separate from this commit. Existing hardware observations apply to their original builds.

## Verification

The CLI reports 0.20.0. All source modules parsed with Python 3.9 grammar. The test suite ran 102 tests with 91 passes and 11 display skips. Native CI and physical testing remain outstanding.
