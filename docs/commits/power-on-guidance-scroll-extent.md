# Power on guidance scroll extent

## Problem

After the wrap correction, real Tk CI still found that expanded shutdown
guidance could receive only 20 pixels of height at unchanged 100% zoom. The
canvas keeps explicit dimensions for its content window, so a new requested
height does not necessarily produce the resize event used to update its
scroll extent. The text could therefore be clipped in a narrow window.

## Decision

Have the new card notify each enclosing scrollable page when disclosure,
card geometry or deferred label fitting changes its content. Reuse the
existing coalesced layout scheduler so the canvas can grow or shrink its
explicit content window. Keep this notification within the power-on card.

Require the guidance's allocated height to cover its requested height in the
real Tk regression, and verify that its bottom can be reached through both
viewports. Add minimum-size 760x610 top/bottom captures and geometry metadata
to the existing GUI review; fail capture if the text is clipped.

## Affected paths

gui/power_on.py requests containing viewport layout. test_power_on_gui.py
checks complete allocation and bottom reachability, with geometry in failure
messages. capture_gui_review.py adds the narrow-window evidence.

## Constraints

No global scrolling rewrite, weakened visibility assertions, hardware action,
firmware claim or catalog change. Keep the existing idle coalescing and
destroy cleanup. Captures use synthetic hardware and do not certify power-on.

## Verification

The focused desktop/wake/Home/guidance/documentation suite completed 96 tests:
73 passed and 23 display-dependent tests skipped in this executor. The capture
module imports successfully and git diff --check passes. The required GitHub
source job must run the strict real Tk and new narrow-capture checks before
merge; local execution cannot create an X display socket.
