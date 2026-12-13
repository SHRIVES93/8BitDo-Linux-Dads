# Diagnostic navigation

## Problem

Backend guidance still pointed to Advanced, Service and Dependencies after
the desktop navigation was consolidated. A player following an error or
repair suggestion could therefore look for a page or trigger control that
no longer exists.

## Decision

Point resume actions to Customize → After resume, saved setup to Customize
→ Recovery, Bluetooth and receiver tasks to their Customize pages, and tools
to Troubleshoot → System checks. Use the controller trigger's current label
and return After resume directly from the diagnostic repair suggestion.

## Affected paths

src/button_buddy/quicksetup.py, startup.py, reconnect.py and doctor.py provide
the guidance. tests/test_doctor.py verifies the updated repair destination.

## Constraints

Change only recovery wording and the existing diagnostic navigation target.
Keep command arguments, service names, generated unit text including its
[Service] section, settings, profile behavior and public JSON structure
unchanged. The GUI keeps the legacy Service target as a compatibility
fallback. This maintenance update adds no feature or release announcement.

## Verification

python3 -B -m unittest tests.test_doctor tests.test_quicksetup tests.test_startup
tests.test_reconnect -q: 61 tests passed. git diff --check passed, and a source
scan found no remaining backend guidance referring to Advanced, the Service
page or Dependencies. The generated unit templates were left unchanged.
Visual review of the integrated desktop is handled with the GUI changes.
