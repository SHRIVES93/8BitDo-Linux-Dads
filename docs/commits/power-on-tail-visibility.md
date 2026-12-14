# Power on tail visibility

## Problem

The strict last-line test scrolled both nested viewports to their maximum.
At 400% zoom, the outer page's navigation and footer extend below the inner
viewport. Scrolling to that outer maximum passes the guidance and produces
a negative screen coordinate even when the text is fully allocated and
reachable. All other tests and the minimum-window capture now pass.

## Decision

Scroll the inner guidance to its end, then move the outer viewport only far
enough to reveal the actual last text line. Use the existing scroll region
without resizing any content. Strengthen the assertion to require the entire
font-sized final line inside both viewports, rather than only its bottom.
Capture this final-line position at every reviewed zoom and at minimum size.

## Affected paths

test_power_on_gui.py corrects the scroll position and preserves full-height,
wrapping, font-size, disclosure and repeated-zoom checks. capture_gui_review.py
records final-line screenshots and viewport coordinates for visual review.

## Constraints

No production behavior, timeouts, CI gates, firmware claims or catalog data
change. The test must not enlarge the scroll region or accept clipped text.
Screenshots remain synthetic presentation evidence, not hardware acceptance.

## Verification

Independent read-only review confirmed that the outer footer invalidates the
two-maxima assumption. The focused guidance/layout/zoom suite completed 33
tests: 13 passed and 20 display-dependent tests skipped locally. The capture
module compiles and git diff --check passes. The required GitHub Xvfb suite
must pass all real Tk assertions and captures before merge.
