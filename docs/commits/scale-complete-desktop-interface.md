# Scale complete desktop interface

## Problem

Desktop zoom changed the general ttk font but Clam supplied a separate table
heading font. Columns, indicators, scrollbar widths, text tags and the F1
guide also retained fixed dimensions. Controls added after startup could use
the wrong size. At large zoom, keyboard focus could move to controls outside
the visible horizontal area, and an outer viewport consumed wheel events
intended for an inner page.

## Decision

Keep one registry of original widget, font, style and image dimensions. Apply
each requested zoom from those originals, explicitly configure table heading
fonts, and size table columns to fit their measured headings. Scale pixel
dimensions while retaining text character widths and row counts. Register
later-created widgets and guide windows immediately; remapping a hidden
panel reapplies its original scaled padding without redisplaying other
hidden panels or compounding sizes.

Use the same two-axis viewport for the main window and F1 guide, including
focus reveal, nested wheel routing and callback cancellation on destruction.
Give every table horizontal scrolling. Open the guide at a screen-capped
size appropriate to the current zoom and reveal its topic text at large
zoom. Wrap long action button labels so they fit a narrow viewport at 400%.

Scale Tk named fonts and the combobox popup font, including existing Tcl
message/file dialog text. Increase confirmation text wrapping with zoom,
cap it to the screen width, and update/reposition already-open Tk dialogs.
Scale the existing mascot PhotoImages in place from retained source copies
so changing poses preserves their current size.

## Affected paths

- `src/button_buddy/gui/zoom.py`: original-size registry, style/font/column/image
  sizing, late window registration and Tk dialog wrapping.
- `src/button_buddy/gui/components.py`: shared two-axis `ScrollablePage`,
  focus/wheel routing and horizontal table scrollbars.
- `src/button_buddy/gui/__init__.py`: register the mascot pose images.
- `src/button_buddy/gui/user_guide.py`: register and size the guide viewport;
  describe the expanded zoom coverage.
- `tests/test_desktop_zoom.py`: real Tk geometry, state preservation, dynamic
  widgets, guide, nested scrolling, long actions and confirmation coverage.

## Constraints

Do not rebuild forms, clear selections, alter unsaved entry contents, change
character/row counts or alter USB/system settings. Preserve negative font
sizes as pixel sizes. Repeated zoom and registration must restore the same
100% dimensions. Use only the existing Tk dependency for runtime image
scaling. Desktop-owned authentication prompts, window-manager chrome and
icons remain controlled by desktop settings; no OS DPI settings are changed.

This is a correction to existing zoom behavior, not a new feature. The
release overview belongs to the release preparation change. Rendering and
hardware wake outcomes must not be inferred from headless checks.

## Verification

- `python3 -m py_compile src/button_buddy/gui/zoom.py src/button_buddy/gui/components.py src/button_buddy/gui/__init__.py src/button_buddy/gui/user_guide.py tests/test_desktop_zoom.py`: passed.
- `python3 -B -m unittest tests.test_desktop_zoom -v`: 11 tests collected;
  the DPI arithmetic test passed and 10 Tk tests skipped because this
  environment has no display. The host rejects the local sockets needed by
  Xvfb, so actual Tk geometry is not locally verified.
- `git diff --check`: passed.
- Integrated headless source suite: 408 tests in 12.376 seconds; 375 passed
  and 33 skipped for the unavailable display. The integrating maintainer
  ran this against the combined scaling and guided-wake working tree.
- Real Tk tests cover 100%, computed TV mode, 200% and 400%, actual heading
  and row geometry, column widths, indicator/scrollbar sizes, mascot images,
  text tags, negative font units, repeated registration, later/hidden panels,
  nested focus and wheel reachability, F1 zoom shortcuts, long buttons and
  safe cancellation of real confirmation dialogs. They operate on fixture
  widgets and temporary configuration only; they perform no wake, suspend,
  service, package or user-setting actions.
- Linux/Xvfb CI and its fixture screenshot artifact must provide the real
  rendering evidence before merging. Physical displays and controllers are
  untested by this change.
