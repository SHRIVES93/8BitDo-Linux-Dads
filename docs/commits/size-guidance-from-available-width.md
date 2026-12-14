# Size guidance from available width

## Problem

The outer-viewport guard alone did not settle the combined narrow setup
view. Wrapped power-on labels still requested their natural text width,
while the containing canvas used that request to allocate the same label.
Both the 900px wake-step test and 760px guidance capture timed out again.

## Decision

Give guidance labels a small fixed width request and let their existing
horizontal fill receive the available space. Continue computing wrap length
from the actual allocation and height from the complete wrapped text. This
breaks the width-request feedback without clipping text or fixing its height.
Use west anchoring to preserve left alignment.

Keep bounded geometry diagnostics in the capture harness: if one Tk update
runs for more than three seconds, collect 24 Configure samples and the
affected viewport and label geometry. The existing independent 30-second
watchdog still fails a stalled capture; the diagnostics never queue layout.

## Affected paths

- `src/button_buddy/gui/power_on.py`: `_label` uses a positive width request
  independently of its wrap length and draws into the parent's allocation.
- `tools/capture_gui_review.py`: report stalled geometry before the watchdog
  exits so a regression can be diagnosed from the source-job artifacts.

## Constraints

Keep all text, firmware caveats, receiver scope and read-only behavior.
Preserve the existing exact wrap, full requested height, final-line
visibility and repeated 100/150/200/400% zoom assertions. Keep controller
catalog and navigation sizing behavior unchanged.

## Verification

- Confirmed width/height behavior against [Tk's widget documentation](https://www.tcl-lang.org/man/tcl8.6/TkCmd/ttk_widget.htm)
  and [Tk 8.6 ttkLabel.c](https://github.com/tcltk/tk/blob/core-8-6-branch/generic/ttk/ttkLabel.c):
  `TextSetup` calculates wrapped text, `TextReqWidth` independently controls
  the positive width request, and `LabelElementSize` retains text height.
- `/usr/bin/python3 -B -m unittest tests.test_power_on_gui.PowerOnGuidanceTests -v`:
  all six non-display guidance tests passed.
- `git diff --check`: passed. Local GUI execution remains unavailable because
  this environment blocks X display sockets.
- The required GitHub source job must pass the unchanged full GUI suite and
  capture review before merge, followed by all required package checks.
- No physical controller, shutdown wake, TV/audio or Steam player test was
  performed during this integration fix.
