# Bound real tk scaling diagnostics

## Problem

After the inherited-option fixes, real-Tk CI passed the basic zoom tests but
stopped producing output before the first full-app scaling result. The run
was cancelled after several minutes. The next test alphabetically is the
controls/indicators/scrollbars/images case; the available log does not show
whether setup or one of its zoom updates blocks. An unbounded Tcl event
loop can prevent a Tk-thread timer from producing a useful failure.

## Decision

Add a 30-second faulthandler deadline to each full-app scaling test. On a
stall it prints the current Python stacks and exits the test process instead
of occupying the CI runner indefinitely. Cancel the deadline during normal
cleanup.

Print flushed checkpoints around App construction, initial zoom, root
updates and the repeated control/table zoom loops. Wrap `ScrollablePage.layout`
only within these tests to sample canvas, requested-content and actual-content
dimensions plus scrollbar visibility. Report the first invocation, the
hundredth and each thousandth, retaining eight recent samples so a repeating
geometry cycle is visible without logging every callback.

## Affected paths

- `tests/test_desktop_zoom.py`: bounded full-app Tk tests and focused
  progress/geometry diagnostics.

## Constraints

Do not guess at or change runtime layout behavior before obtaining the
blocked location and repeated dimensions. Keep the normal widget operations
and assertions unchanged. Scope instrumentation to the full-app scaling
test class and restore patched methods during cleanup. The deadline is
inactive when no display is available and the tests skip. No user, USB,
service, package or system settings are changed.

## Verification

- Stalled evidence: Linux workflow run `49213962610`, source job
  `151399936599`; the last completed line was the passing basic zoom
  preservation test. The maintainer cancelled the run after more than five
  minutes without another completed result.
- `python3 -B -m unittest tests.test_desktop_zoom -v`: 13 tests collected;
  three passed and ten display-dependent tests skipped locally.
- `python3 -m py_compile tests/test_desktop_zoom.py`: passed.
- `git diff --check`: passed.
- The next Linux/Xvfb run must supply the runtime diagnostic. Local checks
  do not establish a root cause or claim the rendering stall is fixed.
