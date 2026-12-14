# Size setup paragraphs from their container

## Problem

The captured geometry identified the existing USB wake explanation as a
remaining natural-width request inside the same responsive scroll area.
The inner canvas was 871px wide while its content requested 1291px, and
WakeControls.details alternated allocations while requesting 1293px from
its current wrap. Power-on labels already requested only 14px as intended.

## Decision

Apply the same parent-owned width contract to the other filled paragraphs
in the setup flow: wake heading/details/results, shared explanatory messages,
and QuickSetup's seven dynamic text fields. Preserve dynamic wrapping and
the complete requested text height. This avoids making stability depend on
which device name, wake result or explanation happens to be longest.

## Affected paths

- `src/button_buddy/gui/usb_wake.py`: responsive heading, details and result.
- `src/button_buddy/gui/quick_setup.py`: progress, device information/status,
  wake summary, TV device, plan summary and hint.
- `src/button_buddy/gui/components.py`: filled explanatory messages.

## Constraints

Keep side-by-side welcome text, portraits, tables and buttons on their
existing sizing rules. Keep user text, confirmation, settings and hardware
behavior unchanged. Preserve all strict geometry and zoom assertions and
the capture watchdog; no skipped GUI check is an acceptable merge result.

## Verification

- [Source run 49301789025](https://github.com/SHRIVES93/button-buddy-95/actions/runs/49301789025)
  at `51d3724e78f098586b1eae9dbc6ffe5699f9cbbc` records the 24-event geometry
  trace and remaining narrow-view hangs. The new bounded diagnostics located
  the additional width request rather than weakening a test.
- `/usr/bin/python3 -B -m unittest tests.test_usb_wake_gui tests.test_desktop_zoom -v`:
  26 non-display tests passed; 14 GUI tests skipped locally because there is
  no permitted X display.
- `git diff --check`: passed. Independent review confirmed all changed
  labels already fill horizontally and derive wrapping from their allocation.
- The full Xvfb suite, screenshots and package builds remain required CI
  checks before merge. No physical hardware test was performed here.
