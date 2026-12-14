# Keep nested setup layout local

## Problem

The combined visual onboarding and motherboard-guidance branch stalls Tk's
event loop in the 900px wake step and when returning from large zoom to the
760px guidance view. The required source job reproduced both hangs and its
watchdog stopped them. The outer viewport observes every nested Configure
event, including wrapped text whose inner viewport already owns its extent.

## Decision

Only remeasure the outer viewport for geometry owned by that viewport.
Walk upward from the changed widget's parent and stop at the nearest
ScrollablePage. A nested viewport's frame may still update its parent;
its canvas and content no longer feed inner wrapping changes back outward.
Preserve the existing direct header/footer updates that keep large-zoom
controls reachable, and retain nearest-viewport power-on disclosure layout.

## Affected paths

- `src/button_buddy/gui/components.py`: scope outer layout invalidation in
  `ScrollablePage._configured` to its directly owned geometry.
- Existing `tests/test_gui_layout.py`, `tests/test_power_on_gui.py` and
  `tools/capture_gui_review.py` exercise the failing cases unchanged.

## Constraints

Do not suppress or relax the narrow-window, repeated zoom, complete text,
last-line visibility or focus assertions. Keep manual scrolling and nested
keyboard focus behavior intact. No controller, wake policy or settings
behavior changes.

## Verification

- Failure evidence: [integration source run 49299279718](https://github.com/SHRIVES93/button-buddy-95/actions/runs/49299279718)
  at head `884b2a5d9605c8152a23d60de7f4b50c2a2f4cf2` timed out in the narrow
  guidance capture and guided wake/TV layout regression.
- `/usr/bin/python3 -B -m unittest tests.test_desktop_zoom tests.test_power_on_gui.PowerOnGuidanceTests -v`:
  13 non-display tests passed; 14 display-dependent tests skipped because
  this environment cannot start a local X display.
- `git diff --check`: passed. Two independent code reviews confirmed the
  viewport ownership boundary and retained outer navigation updates.
- The updated GitHub source job must pass the unchanged full Xvfb suite and
  capture review before this branch can be merged; native package checks
  remain required. No physical hardware tests were performed here.
