# Preview 0 21 0

## Problem

Testers need to tell the Xbox button watcher apart from the earlier automatic reconnect build.

## Decision

Give the standalone Xbox trigger its own preview version and update downloads and hardware acceptance criteria.

## Affected paths

VERSION, README.md, CHANGELOG.md and docs/releases.md.

## Constraints

Keep v0.20.0 available for rollback. Do not claim the new code has passed a physical controller test.

## Verification

The CLI reports 0.21.0. The default service preview includes --trigger xbox and the explicit automatic option generates --trigger connect.
