# Fit scaled dropdowns on screen

## Problem

The 400% shortcut screenshot from PR 33 placed its ten enlarged popup rows
above the top of the screen. The first choices could not be seen or clicked.
Tk's older combobox placement checks whether a popup fits below the field,
then moves the full list above it without checking the available room there.
Enlarging the cached popup font exposed that native placement limit.

## Decision

Register one post hook with each app-owned combobox in the shared zoom
manager. Preserve its existing postcommand script first, including any
changes to values or the requested row limit. Measure the cached list's
current font, selection borders and popup chrome, then cap visible rows to
the greater space above or below the field, respecting its style offsets.
Tk supplies the normal scrollbar for additional choices.

Restore the caller's configured row ceiling after Tk consumes the temporary
cap. Reopening at a smaller zoom can expand the list again. Keep the current
item visible through an additive list Configure binding: Tk selects it before
resizing, so an already-opened list shrinking around its last item needs a
second reveal once actual geometry settles. Native menu popups that do not
use this listbox remain managed by their platform.

The placement and post ordering were checked in the installed
`/usr/share/tcltk/tk8.6/ttk/combobox.tcl`; row metrics were verified against
the [upstream listbox implementation](https://github.com/tcltk/tk/blob/core-9-0-branch/generic/tkListbox.c).
The upstream [popup placement issue](https://core.tcl-lang.org/tk/tktview/001f8d)
also identifies the older behavior. This local correction supports the Tk
versions distributed today without replacing global Tcl procedures.

## Affected paths

`src/button_buddy/gui/zoom.py` registers and sizes native dropdowns.
`tests/test_desktop_zoom.py` checks bounded row calculations and real popup
geometry, current-item visibility, complete scrolling and postcommand
preservation. The 0.32.0 changelog includes the correction discovered during
its visual review.

## Constraints

Keep the enlarged font, native selection and scrolling behavior, requested
row ceiling, values and cached popup. Repeated registration must not wrap the
postcommand twice. Do not change wizard actions, system settings or other
UI styling. Newer Tk can retain its own placement protections. Physical
controller, TV, authorization and suspend behavior are outside this change.

## Verification

`python3 -B -m unittest tests.test_desktop_zoom -q`: 21 tests ran; seven
headless tests passed and 14 real-Tk tests skipped because this executor has
no display. Python compilation and `git diff --check` passed. The local
Xvfb socket restriction was not retried or bypassed.

The new real-Tk regression posts a twelve-item list at middle and low screen
positions at 100%, 150%, 200%, 400% and back at 100%. It checks screen bounds,
the selected R and final Z before scrolling, every item's reachable bounds,
unchanged field/list font size and selected value, and the restored original
height. Its existing postcommand expands the initial four values to twelve
and must run exactly once per opening, without selection-change events.
Linux/Xvfb CI and a fresh 400% screenshot must confirm rendering before merge.
