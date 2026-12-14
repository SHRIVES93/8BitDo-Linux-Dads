# Loginctl property query

## Problem

Button Buddy reported that no local graphical session existed even when logind
listed the user's KDE Wayland desktop. The shared session query supplied one
comma-separated `--property` argument. Unlike `systemctl`, `loginctl` interprets
that as a single literal property name and successfully returns no matching
fields. The test doubles returned all properties anyway, hiding the defect.

## Decision

Request each session property with its own option, as the loginctl manual
specifies. Make the unit-test fixtures honor literal property selection and
check that an ambiguous-session rejection has the intended reason. Add a
private D-Bus fixture to the existing browser integration job so the actual
installed `loginctl` parser and production desktop check are exercised. The
integration check contrasts the empty comma query with repeated options before
checking the reported inactive KDE session and the existing guard boundaries.

## Affected paths

`src/button_buddy/session.py`, its API/browser/resume fixtures in
`tests/test_api.py`, `tests/test_browser_launch.py` and `tests/test_session.py`,
the real-command regression in `tests/loginctl-smoke.py`, and its required
browser workflow step in `.github/workflows/browser.yml`.

## Constraints

Preserve the existing session policy: one matching local desktop can open the
browser while inactive only when logind confirms it is still online. Physical
desktop actions retain their active-session requirement. No session activation,
switching, termination or desktop restart is introduced. Leave valid systemctl
comma lists unchanged. The integration fixture uses its own disposable bus and
fabricated session properties; it never registers with or changes host logind.
Gio is a CI-only fixture dependency, not an application runtime requirement.

## Verification

Before the production fix, the corrected property-selection fixture produced
10 failures in the 35-test API suite, including the reported "No local graphical
session" error for the inactive-online KDE case. After the query correction,
all 35 API, 79 browser and 4 session tests passed. The complete host suite passed
on Python 3.12.16: 770 tests collected, 58 environment-dependent skips.

The real-command regression is required in hosted CI before merge. This local
executor does not permit the private D-Bus daemon to create its socket, so local
unit success alone does not establish real-command integration success. Required
hosted GUI, browser, user-service and native package checks still apply. Physical
RDP, controller, TV and audio acceptance remains a separate user field test.
