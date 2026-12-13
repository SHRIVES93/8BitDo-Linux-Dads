# Group resume controls

## Problem

Changing resume preferences required a second visit to Service to activate the
listener. That page also mixed immediate resume tests with the unrelated saved
setup repair controls, making two kinds of background behavior harder to follow.

## Decision

Place the resume toggle, observed status and confirmed test beside its settings.
Show the actual service state after each change, including failed activation.
Rename the remaining saved-profile page Recovery. Route older diagnostic Service
targets to After resume and select pages by name instead of numeric positions.

## Affected paths

gui/settings.py owns resume controls and callbacks. gui/__init__.py owns Recovery
and navigation. gui/user_guide.py follows the new locations. test_resume_gui.py
checks service and test callbacks without a display; test_gui.py and
test_user_guide.py cover actual widgets, preserved edits and help navigation.

## Constraints

Keep the existing CLI mutations, service lifecycles and config format. Status
reads do not save preferences. Display tests, profile replacement and restoration
retain their confirmations. Unknown status cannot claim the service is disabled.
This reorganizes existing actions and is not a feature or release announcement.

## Verification

python3 -B -m unittest tests.test_resume_gui tests.test_gui tests.test_user_guide
tests.test_home_gui tests.test_quick_gui -v completed 17 tests: nine passed and
eight real-Tk tests skipped without an X display. Coverage includes rejected
activation, a busy toggle, read-only status, display-test consent and stale-edit
callbacks. git diff --check passed. CI runs widget tests under Xvfb; live resume,
Steam, display and login-repair trials remain untested here.
