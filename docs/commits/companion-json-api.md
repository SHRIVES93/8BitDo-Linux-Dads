# Companion json api

## Problem

An optional Steam interface needs a stable way to operate the installed application without copying its hardware logic, parsing terminal output, or selecting arbitrary commands. Concurrent service changes must also agree with the saved login profile.

## Decision

Add a versioned, bounded single-request JSON command. Validate the action and parameters, return explicit errors, reuse the existing settings/display/CLI behavior, and expose capability-aware status. Verify one matching active local graphical session before display, desktop and service actions. Launch the desktop app through a separate user systemd unit. Serialize service/shortcut mutations and their saved preferences inside the child CLI handlers.

## Affected paths

`src/button_buddy/api.py`, CLI registration and listener handler, reconnect and shortcut mutation handlers, `tests/test_api.py`, and `docs/development/companion-api.md`.

## Constraints

Keep the API local and unprivileged. No network server, hardware listener, shell commands, root setup, arbitrary executable paths, or automatic retries. Preserve display restoration safeguards and separate suspended-PC wake requirements. Use settings revisions to reject stale updates. Never hold the parent settings lock while waiting for a child CLI which needs it. A desktop launch response acknowledges the request without claiming visual verification.

## Verification

All 24 API tests passed, including malformed/oversized input, wrong accounts, read-only status, real CLI JSON streams, stale settings, confirmations, action argv, capability checks and ambiguous/mismatched sessions. The actual Python status response passed the compiled TypeScript parser in a temporary cross-language check. The complete local suite ran 185 tests: 169 passed and 16 display-dependent tests skipped without an X server. Hardware and live Steam/KDE trials are not available here; CI runs the GUI suite with Xvfb.
