# Receiver zoom

## Problem
The receiver field enlarged but its popup choices stayed small.

## Decision
Use a shared Tk named font for combobox lists so cached popups follow zoom changes.

## Affected paths
src/button_buddy/gui/zoom.py and tests/test_desktop_zoom.py.

## Constraints
Keep the native list and selection behavior. The popup path is only used in the Linux Tk test.

## Verification
Python syntax checked locally. The Linux test opens the list at 100%, 200%, 300% and back at 100%, comparing field and list fonts, row heights and selected index.
