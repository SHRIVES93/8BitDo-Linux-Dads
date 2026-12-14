# Verification live context

## Problem

Saved wake successes only fingerprinted the selected hub identities, so changing live or saved wake settings could leave them current. Watcher and listener enablement/running changes were absent too. The setup view cached earlier results across entry and could preserve a success when the context could no longer be checked. Adding synchronous service probes to redraws would stall Tk.

## Decision

Probe the selected USB port and expected ID directly through sysfs, recheck identity after reading, and fingerprint its actual upstream wake state and saved policy without product names or other policy owners. Capture bounded public watcher/listener states for only the checks they affect. Unknown context is always stale, including repeated unknown readings. Share probes across checks, and atomically record all Not tested observations for a new trial.

Use the app's existing worker for history probes and writes on selection, test-screen entry and explicit answers/trials. Redraw remains local. Discard results for an obsolete selection without canceling an accepted answer write. Retain dates and failed observations and never infer physical passes. Disable selected export while busy, pending history work or without a target. Passive GUI previews with no worker perform no host probe or history write.

## Affected paths

`verification.py` adds selected context probes, shared snapshots and atomic multi-answer recording. `gui/setup_outcomes.py` refreshes saved observations outside the Tk thread. Persistence and callback tests cover live context, unknown readings, asynchronous selection races and export controls. `docs/quick-setup.md` states when probes run and their limits.

## Constraints

Keep history schema 1 and preserve earlier observations; added context fingerprints make earlier incomplete context stale without rewriting it. A saved Yes remains a user's report. Do not open input devices, mutate services or USB policy, continuously poll the desktop, export private names or auto-certify hardware. Firmware and GPU/Steam version changes are not continuously observed. No changes to companion API or operation handling.

## Verification

`python3 -B -m unittest discover -s tests` completed 561 tests: 521 passed and 40 GUI/environment cases skipped. After adding the final selected-device replacement race check, `python3 -B -m unittest discover -s tests -p test_verification.py` passed all 12 cases and `python3 -B -m unittest discover -s tests -p test_setup_outcomes.py` passed all 18 callbacks. `git diff --check` passed.

Tests use isolated sysfs fixtures, bounded service response doubles and completed/pending worker futures. No host settings are written by passive UI fixtures. A real X display, booted systemd session, USB controller, physical wake, TV or audio hardware was unavailable; Xvfb widget checks remain a CI gate.
