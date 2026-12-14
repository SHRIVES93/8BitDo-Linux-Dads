# Single device setup wizard

## Problem

The desktop could show a raw wake preview telling the user to add --apply in
a terminal. Home already had write actions, but its TV step owned a second
receiver selector and could fall back to a different connected 8BitDo device.
The last step showed a checklist without asking what actually worked.

## Decision

Keep one explicit device selection throughout Home. Capture its original row,
USB port and ID, Bluetooth adapter mapping and capable external hub path.
Reuse the existing wake transaction and strict setup plan/apply backend to
perform supported changes after the labeled in-app approval. Show the chosen
device in the TV step and replace the second selector with Apply recommended
setup. Verified completion advances to testing. Missing, replaced, unsupported
or changed hardware never silently selects another receiver.

Replace Customize's raw preview and unused copy method with Guided setup,
which freshly verifies its explicit selection before entering Home. Retain
the shared manual wake controls. Refresh now preserves only a selected port
and ID, with no first-device fallback.

Ask five short questions about Steam input, the controller TV trigger while
awake, controller wake, picture after resume and audio after resume. Keep
Yes, No and Not tested observations in this app session, with correction and
failure guidance. Reuse the existing Steam, display and suspend actions;
return whether a request started so cancelled confirmations preserve answers
and accepted retries invalidate affected observations. Command completion
never records a pass. Device/configuration changes discard stale results,
while normal navigation, unchanged reads and zoom preserve them.

## Affected paths

gui/quick_setup.py owns the single selected context, reviewed actions and
transition to the new gui/setup_outcomes.py question view. gui/devices.py
routes explicit selections to Home. gui/__init__.py exposes request-start
booleans on its existing confirmed test actions and guards busy display tests.
dependencies.py points an interrupted graphical installation back to a fresh
review in the app instead of defaulting to a terminal handoff.
gui/user_guide.py, docs/user-guide.md and docs/quick-setup.md explain the flow.
The matching callback and Home tests cover identity, observations and test
consent. Layout tests and tools/capture_gui_review.py cover the new controls
and selected-device guidance at the existing review sizes.

## Constraints

Use fixed backend operations and graphical authorization; do not execute a
generated shell string or silently configure another device. Bluetooth wake
continues to belong to the matched USB adapter. Shared hub ownership and
root/host observe-only boundaries remain in the existing helper. Automatic
TV setup still requires the supported 8BitDo input path and Plasma Wayland.
BIOS settings, controller modes and optional Steam Input mappings remain user
actions with guidance. Preserve existing user services and preferences.

These answers are self-reported observations, not journal-backed formal
hardware reports. Finishing applies nothing, preserves failures and leaves
unknown results untested. Evidence captures use fixtures with commands and
settings writes blocked; they do not establish physical compatibility.
No preview infographic is generated.

## Verification

python3 -B -m unittest tests.test_setup_outcomes tests.test_guided_devices_gui
tests.test_quick_gui tests.test_devices_gui tests.test_steam
tests.test_documentation -q passed all 71 tests. The tests cover exact device
selection, unsupported/absent choices, stale worker completion, Bluetooth
adapter mapping, topology/configuration invalidation, cancellation, explicit
test requests, busy guards, corrected answers and no automatic passes.
Repeating that suite with tests.test_quicksetup after the final service
ownership corrections passed all 109 tests.

python3 -B -m unittest discover -s tests -v ran 465 tests successfully, with
37 display-dependent or regular-user-only tests skipped in this root executor.
Real Tk/Xvfb checks and package builds remain required CI gates. The new Home
regression exercises answers through Back, unchanged device refresh and
100%, TV, 200% and 400% zoom, then changes the receiver. The capture helper
reviews the actual Tk interface at those sizes with simulated devices.
git diff --check passed. Physical authorization dialogs, controller behavior,
replug/reboot persistence, firmware wake, TV and audio remain untested here.
