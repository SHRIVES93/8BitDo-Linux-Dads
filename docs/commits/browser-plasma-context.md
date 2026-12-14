# Browser plasma context

## Problem

The sanitized service environment omitted the two Plasma session flags used by
existing desktop diagnostics. A correctly configured Plasma 6 session would
therefore receive a false Xbox + X prerequisite warning from the browser app.

## Decision

Carry KDE_SESSION_VERSION and KDE_FULL_SESSION through the explicit launcher
allowlist and include them in the service environment fingerprint. Keep all
unreviewed shell hooks, Python paths, browser commands and proxies excluded.

## Affected paths

- `src/button_buddy/browser_launch.py`: desktop environment snapshot.
- `src/button_buddy/web_service.py`: environment identity.
- `tests/test_browser_launch.py`, `tests/test_web_service.py`: propagation and
  session identity regression checks.

## Constraints

Do not relax active-desktop validation or inherit the entire systemd manager
environment. These values describe a desktop; they never authorize hardware
changes or substitute for the existing local-session guard.

## Verification

- Launcher suite: 14 passed.
- Service suite: 26 passed, including real HTTP and process checks.
- No graphical Plasma session or physical shortcut was exercised locally;
  the booted-user-service workflow verifies the actual launch boundary.
