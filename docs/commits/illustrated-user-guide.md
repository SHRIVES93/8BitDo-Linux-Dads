# Illustrated user guide

## Problem

The technical guides cover individual features, but players need a visual path from first launch to their first game and a way to find settings after an update.

## Decision

Connect the main README and guide indexes to a task-based walkthrough. Include five desktop captures made under Xvfb with example controller and service data and ship them alongside the native documentation.

## Affected paths

docs/user-guide.md, README.md, docs/README.md, docs/getting-started/README.md, docs/releases.md, assets/guides and the Makefile install target.

## Constraints

Keep automatic setup first. Separate physical wake, TV refresh, Steam and login repair. Show the optional Steam chord separately from the default tap. Leave private paths and hardware identifiers out of captures.

## Verification

Inspected the five windows and ran the two new GUI tests under Xvfb on the preview branch. Both passed. Staged make install and checked 165 local links, fragments and image references on 13 pages with Pandoc. Local unittest discovery passed 122 tests and skipped 15 requiring X. Physical wake and HDMI audio remain untested.
