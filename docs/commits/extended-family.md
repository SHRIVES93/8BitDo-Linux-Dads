# Extended family

## Problem

A receiver light cannot tell a player whether their PC woke or only reconnected.

## Decision

Show mode-specific reports in the USB panel, add a local lookup and let players start private reports in Troubleshoot.

## Affected paths

Compatibility catalog, hardware CLI, setup and device panels, issue template, field guide, roadmap, tests and version metadata.

## Constraints

No automatic uploads. Keep unknown devices unverified and preserve two-cycle validation. Stable release requires physical evidence.

## Verification

Local suite passed 110 tests with 12 graphical skips. Staged documentation resolved 93 references. Catalog and guide match.
