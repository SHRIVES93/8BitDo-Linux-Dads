# Rdp browser launch

## Problem

The browser launcher required a desktop to be active on the physical seat before
it could open the interface. KDE Remote Desktop can intentionally show a virtual
display while leaving that same local graphical session inactive behind the
physical login screen. A working CachyOS RDP session was therefore rejected.
The inactive-session advice also suggested changing a legitimate remote session.

## Decision

Allow the browser launcher and companion `open_desktop` action to use a single
matching local graphical session with `Active=no` only when `State=online`
confirms it remains logged in. Keep the shared check strict by default for all
desktop/hardware and automatic actions. Advertise UI opening independently from
physical controls, and surface the remote-desktop limitation through the existing
Home warning and guarded-action error message. Update directly affected guides.

## Affected paths

`session.desktop_problem`, `browser_launch.launch`, the companion API's session
guard/status/open action, their API/launcher regressions, and browser/companion
API and troubleshooting guides. No frontend assets or protocol version changes.

## Constraints

The UI allowance retains normal-user ownership, graphical environment, one local
session, desktop/type and X11 display checks. Missing/unknown activity and
inactive sessions with unverified or closing state are rejected. Distinct
`Remote=yes` logins remain unsupported. Never activate, unlock, terminate or
switch a session. The loopback authentication, private runtime files, operation
ledger, privileged helpers and existing default active-session gates are intact.
Viewing status and editing labels must remain available without claiming that
all remote setup or physical display/controller tests are supported.

## Verification

The targeted browser API/launcher/operation suite passed 79 tests, the companion
API suite passed 35 and the session suite passed 4. Tests recreate the reported
KDE/user-manager/greeter layout with the real desktop detector, open the browser
without changing its inactive state, and retain strict rejection of hardware
actions. Companion status advertises opening and its warning while physical
capabilities remain unavailable; only the open action receives the UI allowance.
Negative cases cover unknown activity, missing/closing state, wrong user,
remote sessions, ambiguous logins and desktop/type/X11 mismatches.

`python3 -B -m unittest discover -s tests` passed on Python 3.12.16 with 770 tests
collected and 58 environment-dependent skips. `git diff --check` passed. An
independent read-back found no material change to authority gates. Hosted GUI,
browser, user-service and native package checks remain required before merge.
The patched build has not yet been exercised through the user's physical RDP,
controller, television or audio setup.
