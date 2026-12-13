# Reviewed resume snapshot

## Problem

The desktop read saved preferences to decide which display warning to show,
then launched a resume command which read them again. A second writer could
change the display action while the confirmation was open, causing the test
to execute an action the user had not reviewed.

## Decision

Let the core resume operation accept a complete, validated copy of an
explicit settings snapshot. The desktop worker passes the settings used for
confirmation directly to that operation. Keep ordinary CLI and automatic
resume calls loading current saved preferences as before.

## Affected paths

src/button_buddy/session.py validates and copies an explicit snapshot before
any action. gui/settings.py uses the reviewed snapshot for manual tests.
tests/test_session.py covers the core boundary and automatic behavior;
tests/test_resume_gui.py covers a second writer during confirmation.

## Constraints

Do not change saved preferences or hold a settings lock across an action.
Preserve display restoration, display/Steam ordering, automatic delay,
environment refresh and active-session checks. No CLI options, service
lifecycles or companion API fields change. This safety fix adds no feature
or release announcement.

## Verification

python3 -B -m unittest tests.test_session tests.test_resume_gui tests.test_dpms
tests.test_steam tests.test_gui -q: 30 tests completed, 26 passed and four
real-Tk tests skipped without an X display. The regression makes an actual
isolated settings write from the confirmation callback and verifies that
only the reviewed display action runs, while the newer saved preferences
remain intact. Core tests cover copied input, invalid/incomplete snapshots,
fresh automatic reads, delay and the inactive-session gate. Existing display
cleanup tests passed. git diff --check passed. Live displays, Steam and
controller hardware were not exercised.
