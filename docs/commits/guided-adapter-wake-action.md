# Guided adapter wake action

## Problem

The Home wizard displayed an Off USB wake flag but left the user to choose
between on/off, persistence and hub controls. Its Continue button could move
past that disabled setting without applying anything. Discovery also selected
the first receiver automatically, and Bluetooth controller rows named an hci
radio without identifying which USB adapter owned it.

## Decision

Require an explicit adapter selection and offer one primary action: Use this
adapter and enable wake, or save wake when its current flag is already on.
Explain the chosen adapter, restart persistence and capable external hubs
before applying the existing authorized wake transaction. Keep manual on/off,
temporary and hub-scope choices in Customize through the same WakeControls
component and command builder. Keep restoration in the guided screen when a
saved or interrupted policy blocks a new choice.

Read the USB inventory again after the transaction. Advance to the optional
TV step only when the exact selected port and USB ID have an enabled live
flag, matching managed persistent on preference, and the expected enabled
external hubs. Failed or cancelled changes remain on the wake step with their
reason. Unplugged/replaced hardware clears selection instead of choosing a
different receiver. Skip USB wake explicitly continues without applying a
new choice, keeps any failed setup result visible through the test step, and
does not imply that a previous partial change was undone. Busy controls cannot
issue another setup action.

Read the nearest physical USB ancestor of each BlueZ hci adapter from sysfs.
Connected controller rows can then select only the matching USB port and
vendor/product ID. Missing, changed and non-USB mappings offer clear guidance
without guessing by adapter name, list position or controller name.

## Affected paths

gui/quick_setup.py owns selection, primary navigation, progress and verified
completion. gui/usb_wake.py shares manual/guided presentation and wake command
construction, captures expected hub identity, and verifies observed setup
state. bluetooth.py adds read-only adapter ownership metadata to connected
controller records. No privileged helper or host API contract changes.

The user guide, wake guide and quick-setup reference describe the new primary
action, disabled-state recovery and separate manual controls. Callback tests
cover setup failures and device identity. Bluetooth tests exercise real
temporary sysfs paths, and Tk Home/layout tests cover the actual primary
button, explicit skip, hidden manual choices and preserved selection through
100%, TV, 200% and 400% zoom.

## Constraints

Selecting or scanning devices cannot change their wake settings. Only the
labeled action sends an enabled/persistent request for the chosen adapter
and capable external hubs. The shared backend still binds the transaction
to the expected USB ID and handles authorization, shared-hub ownership and
restoration. Root hubs, PCI hosts and firmware settings remain observe-only.
Existing Customize off/temporary/restore behavior stays available.

Command exit status alone cannot prove saved configuration, and even verified
Linux flags cannot prove physical wake. Keep PC wake, controller input, TV
picture and audio results separate. The 8BitDo TV watcher scope is unchanged.
Published v0.31.0 files remain fixed; these corrections target the next patch.

## Verification

python3 -B -m unittest tests.test_usb_wake_gui tests.test_guided_devices_gui
tests.test_quick_gui tests.test_bluetooth_controllers tests.test_home_gui
tests.test_gui_layout tests.test_documentation tests.test_user_guide -q
ran 62 tests: 52 passed and ten Tk/display tests skipped in this executor.
The headless cases include same-ID receivers on separate ports, exact
post-authorization identity, cancellation, unplug/replacement, failed reads,
incomplete persistence, required hub state, stale selection while busy,
unsupported hardware, inline recovery, explicit skip and independent USB/
Bluetooth enumeration failures.

python3 -B -m unittest tests.test_usb_wake tests.test_bluetooth_controllers
tests.test_quicksetup tests.test_devices_gui -q passed all 69 tests.
git diff --check passed. Real Tk/Xvfb tests remain a required CI check; this
executor cannot create the display server socket. Live authorization prompts,
controller radios, reboot persistence, suspend, TV and audio remain untested
on physical hardware by this change.
