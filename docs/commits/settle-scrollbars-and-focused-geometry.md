# Settle scrollbars and focused geometry

## Problem

The bounded LayoutTests diagnostic isolated a two-axis scrollbar cycle at
760×610. The root alternated between a 760×595 canvas with only a horizontal
bar and a 745×610 canvas with only a vertical bar. Content requested 753×584
and the viewport minimum was 760×610; comparing each axis against the
already-reduced canvas kept swapping which bar appeared.

The remaining long-action failure showed a final content width 28 pixels
larger than its earlier minimum, shifting the centered action by 14 pixels
after an earlier reveal. Requested dimensions alone did not identify the
later actual allocation and child packing. The confirmation failure showed
a correctly sized 1203×880 dialog but a still-unallocated 1×1 message label
at 400%, because the test had not processed its pending Map/Configure events.

## Decision

Solve horizontal and vertical scrollbar visibility together from the full
page allocation and both scrollbar thicknesses. Start with neither bar and
allow at most three passes for one bar to require the other; use the settled
viewport dimensions for content sizing. This does not depend on whichever
bar was visible in the preceding event.

Include actual canvas/content allocations in the layout-shape comparison,
and re-reveal when the focused child itself receives Configure after pack or
grid places it. Retain the bounded reveal corrections and outward-only
propagation. Moving the scroll container alone does not match the focused
child, so manual scrolling does not trigger this new child-geometry handler.

Let the confirmation test process events before measuring every zoom level,
including 400%. Keep native dialog behavior and all bounds assertions intact.
Remove the temporary LayoutTests layout/reveal sampling wrappers after their
measurements identified the scrollbar cycle. Retain the 30-second deadline,
concise phase checkpoints and direct long-action/dialog bounds evidence.

## Affected paths

- `src/button_buddy/gui/components.py`: joint scrollbar sizing,
  completed-allocation tracking and focused-child Configure handling.
- `tests/test_desktop_zoom.py`: deterministic scrollbar combinations and
  settled confirmation measurements at all zoom levels.
- `tests/test_gui_layout.py`: removal of temporary layout/reveal monkeypatch
  instrumentation while retaining bounded execution and progress markers.

## Constraints

Preserve hidden/unallocated viewport deferral, current scale and widget
state. Do not add arbitrary delays, unbounded layout/reveal retries or
relaxed bounds. Both scrollbar decisions use one full allocation. Tests
perform no USB, service, package, suspend or user-setting actions.

## Verification

- Causal evidence: Linux workflow `49217955045`, head `484615d`.
  The capture completed 91 screenshots across all zoom levels. The unit
  diagnostic recorded the root scrollbar cycle for more than 60,000
  callbacks before its 30-second deadline, plus the long-action and
  unallocated confirmation-label dimensions described above.
- `python3 -B -m unittest tests.test_desktop_zoom tests.test_gui_layout -v`:
  22 tests collected; six headless tests passed and sixteen real-Tk tests
  skipped locally. The new pure cases cover neither bar, each single bar,
  and each axis causing the other bar to become necessary.
- `python3 -m py_compile src/button_buddy/gui/components.py tests/test_desktop_zoom.py`:
  passed.
- `git diff --check`: passed.
- Real-Tk CI must confirm the previously cycling 760×610 guided step,
  the 400% long action and the settled confirmation bounds. Local results
  do not establish rendering or physical hardware behavior.
