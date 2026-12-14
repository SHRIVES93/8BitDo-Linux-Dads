# Stop resume with unreadable settings

## Problem

Partial-health status correctly disabled service enablement when the settings
file could not be parsed. The companion used that capability to disable the
entire resume-service toggle, so a user could not stop an observed running or
enabled listener even though the API already permitted an explicit disable.

## Decision

Add a separate Stop resume actions button using the existing disable action.
Make it available only for an observed active listener or known enabled login
service, independent of preference readability. Keep the enablement toggle and
preference controls disabled while settings are unreadable. The client method
checks the same observed-state condition before sending the disable request.

## Affected paths

plugins/decky/src/index.tsx adds the stop button; client.ts exposes its observed
availability and stop action. Client tests cover unreadable settings and unknown
enablement, while an API regression verifies that disable is dispatched without
altering the malformed file and enable remains blocked. The companion API guide
documents the explicit recovery action.

## Constraints

Do not create defaults, rewrite malformed preferences, infer service state from
an unavailable manager or bypass existing backend identity, session and saved
intent guards. Preserve the existing listener command and API 1 protocol. Busy
or unresolved-operation states still require current-status review before another
action. Stopping the listener does not establish physical controller or wake results.

## Verification

npm test in plugins/decky passed 22 client tests; npm run build passed TypeScript
checking and generated the Rollup bundle. python3 -B -m unittest tests.test_api
tests.test_decky_bridge tests.test_operations -q passed 68 tests with no skips.
git diff --check passed. Tests use simulated status and service command dispatch;
live Steam navigation, systemd session behavior and physical hardware are untested.
