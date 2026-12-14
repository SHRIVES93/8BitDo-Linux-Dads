# Expose reviewed native features to the local browser

## Problem

The existing companion API covered a small set of status and service controls.
A browser frontend could not replace the native app's controller labels,
discovery, reviewed setup and wake plans, full settings, Bluetooth, shortcuts,
verification history, prerequisites and trial actions without duplicating host
logic or accepting overly broad commands.

## Decision

Add a separate one-request browser adapter over the existing Python modules,
without importing Tk. Expose closed action and parameter sets and exact device
bindings. Rebuild setup, wake, display and package plans from live state and
compare review fingerprints before invoking their existing transactions.

Require an operation UUID for every browser mutation, including discovery, and
store both successful and failed complete envelopes in the existing receipt
ledger. Reuse core dispatch directly rather than nesting its optional receipt
wrapper. Keep transport, authentication and worker lifetime in the local service.

Retain revision-aware labels/settings, explicit HDMI-risk acceptance, OS admin
approval, and exact radio/USB selection. Invalidate affected observations before
a new trial; never interpret a successful command as physical wake or input.
Return allowlisted support JSON for browser download without a server path.

## Affected paths

`src/button_buddy/browser_api.py` provides action classification, validation,
live plan reviews, normal-user dispatch, durable responses and the stdin entry.
`tests/test_browser_api.py` covers the boundary and backend integration points.
`docs/development/browser-api.md` defines request/response shapes and limits.
No existing native handlers or companion protocol were changed.

## Constraints

Preserve existing user data, ownership checks, setup rollback, graphical-session
selection, managed helper verification, device identity and shared hub policy.
No browser-provided shell command, arbitrary path, package list or serialized
plan is executable. Restore can remove an old wake policy when its original
device is disconnected or replaced, without writing to that replacement.

BlueZ discovery remains scoped to the desktop's default radio. Selecting a
different radio refuses explicitly instead of silently substituting it.
Existing `docs/commits/companion-operation-recovery.md` and current operation
code informed receipt semantics; exact receiver setup continues to use the
current `quicksetup`/`reconnect` implementation.

This is a development API, not an accepted stable hardware release. No new
infographic is appropriate. Hardware success remains a dated user observation.

## Verification

`python3 -m unittest tests.test_browser_api tests.test_api tests.test_operations
tests.test_controller_profiles tests.test_config_concurrency tests.test_quicksetup
tests.test_usb_wake tests.test_bluetooth_controllers tests.test_verification -q`
passed all 214 tests, including 41 new browser tests. Browser tests use real
private files, revisions and operation receipts, with mocked host mutations.
They cover stale plans, changed ports/hubs/radios, saved binary wake rules,
interrupted restore readback, HDMI acceptance, package allowlists, manual Steam
observations, trial invalidation, duplicate operation IDs and malformed JSON.

`python3 -m py_compile src/button_buddy/browser_api.py` and `git diff --check`
passed. Physical controllers, suspend/wake, TV/audio, Steam, the desktop
authentication dialog and package installation were not exercised on hardware.
