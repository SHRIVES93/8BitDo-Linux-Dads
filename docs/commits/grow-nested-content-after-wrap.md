# Grow nested content after wrap

## Problem

After correcting paragraph width requests, the full GUI capture and all
559 tests finish without a hang. One repeated-zoom assertion still finds
clipped guidance at 100%: the inner content requests 1330px but retains a
1235px canvas allocation; the detail label receives 607px for 669px of text.
The taller request can propagate after the first scheduled layout pass.

## Decision

Observe Configure events within each viewport's ownership boundary. Keep
the outer page's existing late header/navigation behavior, and schedule
the coalesced inner layout when its requested content height exceeds its
allocation. This allows the late height request to enlarge its scroll area
without using incidental width changes or crossing into an outer viewport.

## Affected paths

- `src/button_buddy/gui/components.py`: late height-growth invalidation in
  `ScrollablePage._configured` for the nearest containing viewport.

## Constraints

Preserve the ownership boundary, keyboard focus and manual scrolling.
Do not introduce timers or recursive Tk updates. Keep the exact wrapping,
full-height, final-line and repeated-zoom assertions unchanged. Hardware
actions and settings behavior remain unchanged.

## Verification

- [Source run 49303053578](https://github.com/SHRIVES93/button-buddy-95/actions/runs/49303053578)
  at `a48b47ecd7cf40601731a89657891be07bcbc162` captured all 245 views and
  completed 559 tests with zero skips and the single height assertion above.
- Reviewed the catalog, TV identity view and narrow guidance capture from
  that exact run; the repeated-zoom assertion remains the unresolved gate.
- `git diff --check`: passed. Independent review confirmed height-only
  inner invalidation and the preserved viewport boundary.
- The unchanged full Xvfb suite and all required packaging checks must pass
  on the new head before merge. Local X sockets remain unavailable.
- No physical hardware test was performed during this correction.
