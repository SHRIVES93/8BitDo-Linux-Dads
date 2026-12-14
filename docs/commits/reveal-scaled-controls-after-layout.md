# Reveal scaled controls after layout

## Problem

After the hidden-page loop was fixed, real-Tk CI completed all 412 tests but
reported seven geometry failures: nested focus, the guide action after
400% zoom, a small long-button overshoot, a dialog coordinate measured
during live zoom, and three System checks actions below their viewport.
Review screenshots also showed first-visited pages retaining their natural
content size inside a much larger canvas.

A focused action can move when zoom changes without another FocusIn event.
The old reveal calculation mixed widget/content coordinates with the
canvas's scroll origin and divided by content dimensions that could still
be changing. An initial allocation could also occur before a canvas became
viewable; its own later Map event did not retry the deferred layout.

## Decision

Retry layout on the canvas's own Map event. Track the viewport/content shape
and reveal its current focused descendant after an actual size change, so
retaining focus through zoom still keeps the action visible.

Compute reveal offsets from widget bounds relative to the canvas on screen
and the canvas's actual scrollregion extent. Allow at most two idle
correction passes for child window positions to catch up with the changed
canvas origin, then propagate outward to an ancestor viewport. Scrolling
alone does not change the tracked shape and cannot start another shape-based
reveal chain. Existing destruction cleanup cancels the tracked callbacks.

Keep native Tk dialog placement unchanged. The live-dialog test now processes
real Map/Configure events after its 100→200→100 zoom sequence before measuring
positions; `update_idletasks` alone did not process those X events. Its bounds
and cancelled-answer assertions remain intact.

## Affected paths

- `src/button_buddy/gui/components.py`: initial Map retry, retained-focus
  layout handling and bounded reveal correction using actual scroll extents.
- `tests/test_desktop_zoom.py`: scrollregion arithmetic regression,
  first-visit allocation checks, retained guide focus through zoom and
  settled live-dialog measurement.

## Constraints

Preserve the hidden/unallocated canvas guard and the 30-second real-Tk test
deadline. Do not rebuild widgets, change selections, shrink fonts, weaken
visibility assertions or modify native dialog behavior without evidence.
Every correction chain has a fixed two-pass bound and only propagates
outward. Tests perform no external or system-setting actions.

## Verification

- Prior rendering evidence: Linux workflow run `49216006922`, source job
  `151406502707`, head `ca270`; 412 real-Tk tests completed in 24.074 seconds
  with seven failures and no errors/skips. The hidden Recovery regression
  passed. The separate capture step timed out and is being diagnosed in
  its own test-only change.
- `python3 -B -m unittest tests.test_desktop_zoom -v`: 17 tests collected;
  five headless tests passed, including the new canvas/scrollregion
  arithmetic regression, and twelve display-dependent tests skipped.
- `python3 -m py_compile src/button_buddy/gui/components.py tests/test_desktop_zoom.py`:
  passed.
- `git diff --check`: passed.
- Independent source review found the coordinate calculation and bounded
  outward correction consistent with the intended behavior. Linux/Xvfb
  must verify the seven recorded failures and the new first-visit checks;
  local checks do not establish rendering or hardware outcomes.
