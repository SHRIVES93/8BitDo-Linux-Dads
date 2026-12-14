# Desktop session guidance

## Problem

The browser launcher told a user to sign back in even though KDE and Wayland
were correctly detected. Their graphical session was inactive while the
background user-service manager was active. The same generic error covered
missing displays, multiple logins, unknown activity and environment mismatches,
so it obscured the actual reason for rejection.

## Decision

Return an actionable explanation or no problem from the shared desktop selector.
Keep `active_desktop()` as the boolean interface used by automatic actions, and
surface the explanation through the browser launcher and both companion APIs.
Distinguish an explicit inactive result from a missing activity property. Add
plain-language troubleshooting and reproduce the reported KDE, manager and
other-user greeter layout in the launcher regression.

## Affected paths

`src/button_buddy/session.py`, `src/button_buddy/browser_launch.py`,
`src/button_buddy/api.py`, their API/launcher regression tests, and
`docs/troubleshooting/README.md`.

## Constraints

Preserve the existing same-user, single-local-graphical-session, active-session,
desktop-name and display-matching policy. Keep the `session_unavailable` API code
and boolean capabilities compatible. Never activate, unlock, terminate or create
a session as part of a launch or API request. The diagnostic change does not
repair Plasma or claim a successful physical desktop/controller test.

## Verification

The browser API/launcher/operation suites passed all 79 tests; the companion API
suite passed 32 and the session suite passed 4. The reported-layout regression
uses the real desktop detector, rejects an inactive user session despite an
active manager, and admits launch only after that graphical session becomes
active. Rejection starts neither the service nor browser; API errors retain
their code and carry the reason without executing hardware actions.

`python3 -B -m unittest discover -s tests` passed on Python 3.12.16: 767 tests
collected, with 58 environment-dependent skips in this executor. Hosted checks
must still run the complete GUI, browser, user-service and packaging gates.
`git diff --check` passed. Foreground switching, Plasma recovery, controller
input and physical display behavior were not exercised by these tests.
