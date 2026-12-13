# Quick setup desktop

## Problem

The four-step walkthrough requires switching between tabs even when a player wants the standard TV setup.

## Decision

Open a read-only Quick setup check on first run. Put proposed changes first and use one Apply setup action. Keep the manual guide available under Advanced and update affected desktop settings after a verified change.

## Affected paths

src/button_buddy/gui/__init__.py, guide.py and quick_setup.py, tests/test_quick_gui.py and test_setup_guide.py, README and setup guides.

## Constraints

Run checks and installation off the Tk thread. Prevent stale approvals after failure. Preserve all existing tabs, the manual shortcut workflow and first-run preferences.

## Verification

python3 -B -m unittest discover -s tests ran 102 tests, 91 passed and 11 required an X display. Headless callback tests cover port selection, blocking and retry, and updating the settings view. The graphical tests and physical reconnect need a desktop.
