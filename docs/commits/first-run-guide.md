# Give new players a starting point

## Problem

First-time users opened a device list with no route through dependency selection, connection, the TV shortcut and optional Steam behavior. Existing players need to keep control over their working setups.

## Decision

Add a four-step Setup tab that reuses the existing mascot and routes to the original controls. Show it initially when settings are missing or still match the starter file. Keep it accessible after dismissal. Remember an explicit skip or finish with an exclusive local marker beside the settings.

## Affected paths

README.md links to the walkthrough.
The gui package registers SetupGuide and indexes pages by title. Its guide module owns the navigation and first-run preference. The new tests/test_setup_guide.py covers that policy and real Tk interactions. docs/setup.md explains the flow.

## Constraints

Preserve the five existing tab positions and their confirmation dialogs. Navigating the guide cannot change device pairings, run the TV refresh, enable the listener or write settings. A failed preference write should leave the app usable.

## Verification

On macOS, `python3 -B -m unittest discover -s tests` found 46 tests. 38 passed, including both preference tests. Eight tests need a Linux display and were skipped locally. The new Linux tests exercise navigation, skipping and revisiting Setup without using real controller hardware or Steam.
