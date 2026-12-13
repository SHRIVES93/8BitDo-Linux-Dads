# Share Steam selection across the wizard and listener

## Problem

Opening controller settings used the logind listener as a gateway to Steam.

## Decision

Move launcher selection and URI dispatch to steam.py. Keep short process queries shared and let the listener coordinate resume events.

## Affected paths

src/button_buddy/session.py, steam.py, process.py, shortcut.py, tests/test_steam.py, two adjusted regression tests and docs/architecture/README.md.

## Constraints

Respect an existing client and never start a closed one without the saved preference.

## Verification

Local unittest discovery passed 39 tests with six display skips. The suite exercises both Steam URIs, the closed client and a conflicting Flatpak preference.
