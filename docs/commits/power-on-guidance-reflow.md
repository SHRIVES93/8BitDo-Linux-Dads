# Power on guidance reflow

## Problem

The first real Tk CI pass found that the new shutdown guidance could retain
its cached wrap length when mapped or zoomed without changing its allocated
width. The new narrow-window fixture also invoked a reconstructed disclosure
before bringing it into view. This left four strict GUI assertions failing
even though the screenshot capture pass completed.

## Decision

Notify widgets after zoom reapplies a cached wrap length. The power-on card
labels listen for that event, mapping and geometry changes, then coalesce a
single refit after idle. Use the actual allocated width, skip hidden or
unallocated labels, avoid identical writes and cancel queued work when a
label is destroyed. Existing labels do not subscribe to the new event.

Bring the disclosure into view before invoking it in the Tk tests, just as
the screenshot review does. Retain the visibility and exact wrapping
assertions, add repeated zoom and hide/show checks, and include geometry
details when an assertion fails.

## Affected paths

gui/zoom.py emits the queued wrap notification. gui/power_on.py owns the
bounded refit lifecycle. test_power_on_gui.py exercises reachable controls,
100%, TV, 200% and 400% sizing, repeated zoom and disclosure reuse.

## Constraints

Do not weaken the GUI gate or infer physical power-on support from a rendered
card. No manufacturer evidence, wake action, settings, release file or API
contract changes. No periodic polling, new dependency or unrelated UI
refactor. The existing scalable fonts and scrollable viewports remain shared.

## Verification

The focused desktop, wake, Home, guidance and documentation suite completed
96 tests: 73 passed and 23 display-dependent tests skipped locally. The
executor cannot create an X display socket, so the required source job must
rerun the real Tk cases before merge. git diff --check passed. The previous
CI run captured 216 real Tk views with synthetic hardware; they are layout
evidence only, not motherboard or receiver acceptance.
