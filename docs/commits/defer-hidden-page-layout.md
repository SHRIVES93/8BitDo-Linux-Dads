# Defer hidden page layout

## Problem

The bounded real-Tk diagnostic located the stall in the controls test's
200% update. The hidden Recovery page still had a 1×1 canvas, while its
requested and forced content widths alternated between 1207 and 1317
pixels. More than 53,000 layout callbacks ran before the 30-second deadline.
Sizing a hidden canvas from wrapped content kept feeding its own changed
request back into the next layout.

## Decision

Clear the pending layout callback, then defer sizing until the canvas is
viewable and has an allocated width and height greater than one pixel.
`winfo_viewable` also checks mapped ancestors, covering previously opened
pages hidden by a containing notebook. Schedule layout when the page or an
ancestor maps; Configure remains responsible for newly allocated sizes.
This resumes deferred work when a tab reopens even if its canvas dimensions
did not change while hidden.

Keep the bounded faulthandler deadline and concise update checkpoints, but
remove the repeating geometry instrumentation after it identified the
cause. Add a direct guard regression and a real-app Recovery sequence that
hides, zooms to 200%/400%, reopens and returns to 100% without changing its
log text or an unsaved resume-delay setting.

## Affected paths

- `src/button_buddy/gui/components.py`: `ScrollablePage` Map scheduling and
  visible/allocated layout guard.
- `tests/test_desktop_zoom.py`: headless guard coverage, real Recovery
  hide/zoom/reopen coverage and removal of high-volume layout diagnostics.

## Constraints

Do not change content-size calculations for visible, allocated viewports or
drop current zoom settings while hidden. Do not reopen hidden tabs, rebuild
widgets, lose unsaved state or perform recovery/system actions. Keep the
test deadline so a future geometry cycle produces a bounded failure.

## Verification

- Causal evidence: Linux workflow run `49215413237`, source job
  `151404607053`; hidden Recovery canvas 1×1, no mapped scrollbars, content
  widths 1207↔1317 at height 504, with the Python stack blocked in the
  controls test's 200% `root.update()`.
- `python3 -B -m unittest tests.test_desktop_zoom -v`: 15 tests collected;
  four headless tests passed, including the new visible/allocation guard,
  and eleven real-Tk tests skipped locally without a display.
- `python3 -m py_compile src/button_buddy/gui/components.py tests/test_desktop_zoom.py`:
  passed.
- `git diff --check`: passed.
- Linux/Xvfb must rerun the previously blocked 200% controls update and the
  new actual Recovery regression. Local results do not prove rendering or
  hardware behavior.
