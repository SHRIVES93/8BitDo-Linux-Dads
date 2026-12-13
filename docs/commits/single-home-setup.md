# Single home setup

## Problem

Home contained both automatic setup and a second four-step tour linking to the
same controls. Maintaining the tour's navigation, first-run marker and help
copy duplicated the manual Customize pages and the offline F1 guide.

## Decision

Make QuickSetup the direct Home view. Remove the old tour and its unused
first-run preference. Keep Customize available from Home and explicitly direct
Bluetooth users there. Use the existing F1 reference for instructions.

## Affected paths

gui/__init__.py and quick_setup.py own the single Home flow. Delete gui/guide.py
and its tour-only tests. test_home_gui.py covers read-only manual navigation and
the review/apply flow; quick callback and offline-help tests follow the direct
Home view. The offline Home topic uses the current navigation.

## Constraints

Preserve all manual controls, Bluetooth pairing, offline help, review before
applying, asynchronous work and concurrent-edit protection. Existing setup-seen
markers are harmless and need no migration. This consolidates existing behavior
without adding a feature or changing the release version.

## Verification

python3 -B -m unittest tests.test_quick_gui tests.test_home_gui
tests.test_user_guide -v completed eight tests: four callback tests passed and
four real-Tk tests skipped because this executor has no X display. The Linux
source CI job runs those widget tests under Xvfb. git diff --check passed.
Physical controller, Bluetooth and TV trials remain untested locally.
