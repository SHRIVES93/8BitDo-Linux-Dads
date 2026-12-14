# TV zoom

## Problem
The fixed desktop window is hard to read from a couch.

## Decision
Maximize at launch and scale fonts and controls in place. Use a scrollable viewport for overflow. Ctrl+0 restores TV sizing.

## Affected paths
src/button_buddy/gui/__init__.py, src/button_buddy/gui/zoom.py, tests/test_desktop_zoom.py and docs/user-guide.md.

## Constraints
Session only. Targets the desktop main window. Leave Decky and system display settings alone.

## Verification
Python compilation and isolated DPI cases passed. Run the Tk interaction test under Xvfb and confirm readability on a physical TV before release.
