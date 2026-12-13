# Controller trigger selector

## Problem

Two independent enable buttons represented mutually exclusive TV triggers and
did not show the saved choice. Their technical Stop watcher label also obscured
the option for turning off controller refresh.

## Decision

Show one Refresh TV when selector and explicit Apply trigger action. Read the
recognized saved trigger through reconnect.inspect_unit instead of parsing the
service again. Keep a separate confirmed Turn off controller refresh action that
works even when no receiver or controller is connected. Refresh observed state
after a successful change and leave unknown or customized units for review.

## Affected paths

gui/devices.py owns the selector, observed trigger and asynchronous USB refresh.
gui/user_guide.py follows the controls. test_devices_gui.py covers intent versus
saved state and disconnected removal; the existing desktop callback fixture in
test_reconnect.py uses the selector. This consumes the shared inspector introduced
by the managed-controller-inspection change.

## Constraints

Choosing a value alone must not apply it. Keep the existing CLI path, confirmation
dialogs, strict managed-unit protections and USB ID checks. Do not require device
selection to disable a managed watcher. This consolidates existing controls, with
no new feature or version change.

## Verification

python3 -B -m unittest tests.test_devices_gui tests.test_reconnect
tests.test_quick_gui tests.test_user_guide -q completed 23 tests: 21 passed and two
real-Tk help tests skipped without an X display. The tests cover both triggers,
cancelled approval, custom units, read-only selection and removal while hardware
is disconnected. git diff --check passed. Physical controller/TV trials remain
untested; CI exercises Tk widgets under Xvfb.
