# Capture focused gui controls

## Problem

The complete GUI artifact from Linux run `49217955045` contains all four
zoom levels, but a page's top and bottom do not necessarily show its controls.
At 400%, the masthead fills most overview images while scrolling to the bottom
can pass the middle actions. The inline shortcut images also retained focus
on the TV receiver selector, leaving the expanded shortcut outside the view.
Those images alone cannot establish the visibility of the relevant controls.

## Decision

Keep the overview and bottom images, and add explicit focus/reveal captures
of the actual widgets. Cover the Home adapter table, selected wake guidance,
primary wake action, inline shortcut, Try suspend and Finish controls. Include
representative controls on every Customize page, dynamic Troubleshoot repair
buttons and System Checks actions. Capture both ends of wide tables so their
first and last headings can be reviewed at 400%.

Record the focused widget's screen bounds with its image. Stop if the fixture
would produce more than 250 images. The existing operation watchdog and
workflow timeout still bound any layout or focus loop.

## Affected paths

- `tools/capture_gui_review.py`: focus/reveal helpers, additional real-widget
  views, focused-widget geometry metadata and the image-count limit.

## Constraints

- Focus and scroll controls without invoking their commands. In particular,
  do not apply USB wake, suspend, install a shortcut, open Steam or follow
  external guide links. Existing fixture command and configuration guards
  remain in force.
- Keep every existing zoom level, overview, dropdown, guide and native-dialog
  view. Do not resize widgets to make the evidence fit or treat screenshot
  capture as a replacement for the separate geometry tests.
- The screenshots remain fixture-only presentation evidence. They do not
  establish hardware wake, TV recovery, audio or controller compatibility.
- Keep review artifacts outside the release/checksum bundle. No workflow,
  application runtime or release artifact boundary changes are included.

## Verification

- Parsed the helper's AST and imported it with file writes and subprocess
  execution patched to fail. Import did not load Tk or Pillow, and the four
  fixture devices remained available.
- `python3 -B tools/capture_gui_review.py --help` passed without creating a
  window or executing capture.
- `git diff --check -- tools/capture_gui_review.py
  docs/commits/capture-focused-gui-controls.md` passed.
- Actual focused captures require the next Linux/Xvfb run. Local verification
  is limited to import safety and source review because this environment
  cannot create the display server's sockets.
