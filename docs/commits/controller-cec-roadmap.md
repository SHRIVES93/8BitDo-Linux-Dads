# Controller and HDMI-CEC roadmap

## Problem

Players can see individual USB observations and the 1.0 checklist but have no way to tell which controllers or TV controls we plan to test next.

## Decision

Link a player-facing roadmap from the README, guide index and release plan. Give each controller a concrete test and stage optional CEC support from adapter checks through manual control to automation.

## Affected paths

README.md, docs/README.md, docs/releases.md and docs/roadmap.md.

## Constraints

Keep automatic setup first. Distinguish PC wake, TV power, input selection and audio. Preserve the current compatibility catalog and release criteria. No new hardware support is claimed.

## Verification

Staged make install with a temporary DESTDIR and rendered the README, guide index, section guides, release plan and roadmap with Pandoc in GFM mode. All 115 local references across 12 pages resolved, including heading anchors. No controller, TV or soundbar was tested.
