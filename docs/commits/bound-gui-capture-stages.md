# Bound gui capture stages

## Problem

The capture step in Linux run `49216006922` produced all eighteen 100% images,
including its test confirmation, then timed out after three minutes without
any progress output. The partial images do not distinguish dialog completion,
table measurements, changing zoom or the next Tk event update.

## Decision

Record flushed operation checkpoints in both the CI log and `progress.log`
inside the existing review artifact. Mark application construction, image
captures, confirmation completion, table measurements, zoom changes and each
Tk update boundary.

Use a 30-second faulthandler deadline between checkpoints. It prints the
Python stack and exits if a native Tk event loop cannot settle; unlike a Tk
timer, the watchdog can fire while that event loop is blocked. Cancel the
watchdog when the capture command exits normally or raises an exception.

## Affected paths

- `tools/capture_gui_review.py`: bounded stage diagnostics and a persisted
  progress log for partial review artifacts.

## Constraints

- Preserve the same actual widget operations, fixture-only command guards,
  images, zoom values and native confirmation response. This is diagnosis,
  not a production layout change or an alternative test result.
- Do not reset the watchdog from recurring layout callbacks; a geometry loop
  must expire rather than continually extending its own deadline.
- Keep the workflow's three-minute outer limit, failure status and separate
  review artifact unchanged. Do not execute capture or file writes on import.

## Verification

- Parsed and imported the helper with file writes and subprocess execution
  patched to fail; import remains inert and the fixture inventory remains
  available without loading Tk or Pillow.
- `python3 -B tools/capture_gui_review.py --help` passed without creating a GUI.
- `git diff --check` passed for the helper and this note.
- The next Linux/Xvfb capture run must identify the blocked operation or
  produce the remaining zoom views. No local display or hardware result is
  claimed by these checks.
