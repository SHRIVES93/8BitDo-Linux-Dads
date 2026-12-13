# Quick setup preflight

## Problem

Players need to identify USB inputs, install tools and coordinate two services before trying a reconnect. Duplicate resume actions can refresh the TV twice.

## Decision

Provide a read-only setup command and an explicit apply path. Recheck approved packages, verify the physical gamepad and active login services, and recover prior user settings and service state on failure. Suppress the manager environment dump during reconnect activation.

## Affected paths

src/button_buddy/quicksetup.py, cli.py and reconnect.py, tests/test_quicksetup.py and test_staging.py, docs/quick-setup.md.

## Constraints

Only load xpad for a matching unbound interface. Preserve the existing Steam hook and binding. Leave firmware and wake policy alone. Never claim the display check proves hardware wake.

## Verification

python3 -B -m unittest discover -s tests ran 97 tests, 88 passed and 9 needed an X display. The CLI reported missing tools and desktop access in the container. USB hardware, KScreen, systemd and installation were simulated in the new tests.
