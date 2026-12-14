# Bound power on layout updates

## Problem

Real Tk CI exposed a feedback loop when the new card requested layout in all
ancestor viewports on every geometry or no-op wrapping notification. Opening
help and changing zoom could keep geometry work active until the existing
30-second test/capture timeout stopped it.

## Decision

Notify only the nearest scrollable page, which owns the card's content
extent. Remove the pane-wide Configure notification and stop a label refit
when its wrap is already correct. Keep one deferred layout request for
explicit disclosure changes and changed selection text. This retains the
small-window height correction without feeding outer allocation back into
the inner page.

## Affected paths

gui/power_on.py owns the local notification boundary. Existing full-app zoom,
help, strict guidance allocation/reachability tests and narrow GUI captures
remain the verification gates; no assertion or timeout was relaxed.

## Constraints

Use the existing coalesced after-idle layout scheduler. Do not poll, rewrite
global scrolling, relax the CI gate or change firmware/controller behavior.
The catalog and diagnostics remain read-only and no release assets change.

## Verification

The focused power-on, wake, Home, zoom and layout suite completed 59 tests:
34 passed and 25 display-dependent tests skipped locally. git diff --check
passed. Independent read-only review agreed that the nearest viewport and
actual-change boundary address the feedback path. The required GitHub Xvfb
source job must verify the unchanged strict tests and captures before merge.
