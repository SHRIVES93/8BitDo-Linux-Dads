# Automatic login repair

## Problem

A separate terminal command leaves existing desktop users without an obvious way to protect a working setup.

## Decision

Offer login repair in the Home plan. Save it after the services pass verification and respect an explicit opt-out. Give existing installations controls for saving, repairing and disabling under Customize → Service.

## Affected paths

The quicksetup module, GUI, setup and desktop tests, README, customization and quick setup guides, release plan, changelog and VERSION.

## Constraints

Keep checks read-only. A failed first save must unwind setup. Changing the saved reference and running an immediate repair from the desktop require confirmation.

## Verification

Ran python3 -B -m unittest discover -s tests. 122 passed and 13 GUI tests skipped locally. The staged guides passed 133 reference checks. The isolated home install, recovery, upgrade and uninstall check passed. Physical controller, TV and Plasma login trials remain pending.
