# Keep guided adapter identity

## Problem

The TV setup backend could choose the only connected 8BitDo receiver without
knowing which adapter the user selected earlier in the Home wizard. A device
replacement between the wake step and the TV check could become a new setup
target before the existing reviewed-plan comparison had a chance to detect it.

## Decision

Let guided callers supply the original USB port and expected vendor/product
ID. Require both to match current discovery before proposing controller
actions, and carry that expected identity through package approval, driver
setup, service configuration and final verification. A missing target,
replacement device or unsupported adapter stays blocked instead of falling
back to another receiver. Keep the optional argument absent for existing CLI
callers, preserving their current explicit-port and single-receiver behavior.

## Affected paths

src/button_buddy/quicksetup.py adds Plan.expected_id and the keyword-only
check(expected_id=...) argument. Controller discovery validates the original
target, while apply and its post-install checks retain it. The configuration
guard also checks the selected port and expected identity.

tests/test_quicksetup.py covers a missing port, an initially replaced device,
another receiver on a different port, a Bluetooth adapter alongside an 8BitDo
receiver, invalid IDs, identity retention after success and replacement while
package installation waits for approval.

## Constraints

Discovery and plan creation remain read-only. Do not broaden the 8BitDo TV
watcher, identify devices by their display names, or change the privileged wake
helper. Preserve reviewed package lists, existing configuration transactions,
rollback, saved user preferences and the distinction between configured
software and physically confirmed controller wake.

## Verification

python3 -B -m unittest tests.test_quicksetup -q passed all 28 tests with zero
skips in an isolated checkout containing exactly this change. This includes
the six new identity regression tests and the existing setup, concurrency,
settings-preservation and rollback cases. git diff --check passed for that
checkout. USB topology, systemd and installation are simulated; physical
controllers, desktop authorization prompts, suspend wake, TV and audio were
not exercised. The desktop will consume the strict argument in a following
change.
