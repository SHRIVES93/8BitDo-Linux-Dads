# Guided controller wake setup

## Problem

Home previously checked one 8BitDo receiver and sent users to another page
and then a terminal to change USB wake. Connected controllers were difficult
to review together, and an already-enabled flag did not provide a way to save
its persistence or include a required external hub without toggling it off.

## Decision

Keep the initial setup on Home as Devices, USB wake, optional TV & Steam,
and Test & finish. Reuse one WakeControls component in Home and Customize.
Show the current flag separately from its per-port saved preference, provide
one-click on/off actions, save the current choice without changing it, and
offer restoration separately. Preserve saved hub scope when changing only
persistence. Refresh the observed state after successful or cancelled actions
and identify the original port in completion messages.

List USB results independently from connected Bluetooth controller results.
Use BlueZ Connected plus Icon, Class or Appearance categories across all
adapters; never infer gamepads from their names or show cached disconnected
entries as connected. Bluetooth controller rows explain their shared adapter
wake policy. Keep unfamiliar USB devices behind an explicit discovery option.

Reuse the existing optional shortcut wizard inside the TV step, retain TV
defaults and previously saved choices, and keep physical suspend testing
explicit. Register lazily created controls with the desktop's TV zoom.

## Affected paths

gui/quick_setup.py owns the guided navigation and inventory. gui/usb_wake.py
owns shared wake controls; gui/devices.py consumes them. gui/commands.py waits
for graphical authentication and the bounded privileged transaction instead
of timing out its parent. bluetooth.py supplies read-only connected-controller
discovery. quicksetup.py points wake guidance into Home, and
gui/shortcut_wizard.py accepts the existing flow's optional inline parent.

The user guide, quick-setup reference, USB and wake guides, setup entry and
offline F1 topics follow the actual controls. Callback tests cover identity,
shared-hub intent, cancellation, partial discovery failures and restoration;
widget tests exercise navigation, small-window reachability and TV zoom.

## Constraints

Keep the privileged USB transaction in the shared wake backend, retain exact
port and expected USB ID on GUI writes, and keep root hubs and the PCI host
observe-only. Broad discovery does not broaden the 8BitDo TV watcher. Preserve
concurrent-settings checks and explicit login-repair opt-outs. Continue,
Back and Finish never install or apply hidden changes. No completion marker
or enabled flag can stand in for a physical wake, display, audio or input test.
The feature targets the next preview; published v0.30.1 bytes stay unchanged.

## Verification

python3 -B -m unittest tests.test_usb_wake_gui tests.test_guided_devices_gui
tests.test_bluetooth_controllers tests.test_quick_gui tests.test_devices_gui
tests.test_home_gui tests.test_gui_layout tests.test_documentation
tests.test_user_guide -q ran 47 tests: 37 passed and ten
real-Tk tests skipped because this executor has no X display. The tests cover
same-ID receivers on distinct ports, explicit on/off and temporary choices,
saved hub scope, interrupted and replaced-device policy restoration, cancellation, stale
selection completion, unsupported flags, independent USB/Bluetooth failures,
and connected-device category filtering.

The existing quick-setup, shortcut, general GUI, layout and zoom suite ran 34
tests with 23 passes and 11 display skips; all 13 reconnect tests passed.
git diff --check passed. CI must run the real-Tk tests under Xvfb, including
100%, TV-mode and 200% scaling. No controller, live polkit, suspend, Steam,
Bluetooth radio or TV hardware was exercised on this executor.
