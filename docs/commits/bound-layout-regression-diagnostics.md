# Bound layout regression diagnostics

## Problem

Real-Tk CI at `9b4769a` passed first-map allocation, nested focus and guide
focus coverage, but still reported the long-action and confirmation tests
as failures. A later LayoutTests case stopped completing before unittest
could print those failure details. That class did not yet have the bounded
deadline used by the full-app zoom tests.

## Decision

Add a 30-second faulthandler deadline and flushed setup/update/action
checkpoints to LayoutTests. Scope read-only layout/reveal instrumentation
to those tests and report eight recent geometry/scroll states at callback
counts 100, 1000 and each 10000. This identifies the exact guided step and
whether repeated sizing or reveal callbacks cause the stall.

Print the long action's actual/requested dimensions, font, viewport,
scrollregion and relative position before assertions. Print confirmation
window/message/button bounds, screen size, font and wrap length before its
bound checks, and print caught inspection tracebacks immediately. A later
test stall can no longer hide those earlier measurements.

## Affected paths

- `tests/test_gui_layout.py`: bounded diagnostics for application action
  reachability and the guided wake/TV case.
- `tests/test_desktop_zoom.py`: immediate geometry evidence for the two
  remaining scaling failures.

## Constraints

This change must not modify runtime widget behavior or weaken assertions.
Instrumentation is test-scoped and restored during cleanup. The deadline
does not run when the display-dependent class is skipped. The fixture
values and geometry contain no hardware or user settings.

## Verification

- Prior evidence: cancelled Linux workflow run `49217291960` at head
  `9b4769a`. The last completed LayoutTests result was controller/recovery
  reachability; the following guided-wake case produced no completed result
  before cancellation. FullWidget first-map, nested-focus and guide tests
  had passed; long-action and confirmation tests had reported failures.
- `python3 -B -m unittest tests.test_desktop_zoom tests.test_gui_layout -v`:
  21 tests collected; five headless tests passed and sixteen display tests
  skipped locally.
- `python3 -m py_compile tests/test_desktop_zoom.py tests/test_gui_layout.py`:
  passed.
- `git diff --check`: passed.
- The next real-Tk run must provide the missing geometry/stack evidence.
  No remaining runtime failure is claimed fixed by this diagnostic change.
