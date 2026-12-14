# Share graphical session selection

## Problem

Companion requests rejected ambiguous or stale desktop sessions, but background
resume and controller actions accepted any active graphical login for the user.
The same installed preferences could therefore target different sessions.

## Decision

Move the existing strict selector into `session.active_desktop` and reuse it from
the API and existing background call sites. Require a single local graphical
login with matching desktop and display type, with X11 display matching.

## Affected paths

`src/button_buddy/session.py`, `src/button_buddy/api.py`, session regression tests
and the shared API contract.

## Constraints

No display, login or service is created or switched. Multiple graphical sessions,
unknown desktops and stale environment values remain unsupported and fail closed.
Interactive explicitly reviewed CLI snapshots retain their existing behavior.

## Verification

API session cases cover inactive, remote, ambiguous, wrong user, desktop and X11
mismatch. Session tests prove automatic resume skips both display and Steam for
ambiguous logins. The targeted API/session suites pass. No real login manager,
Steam session, controller or television was exercised locally.
