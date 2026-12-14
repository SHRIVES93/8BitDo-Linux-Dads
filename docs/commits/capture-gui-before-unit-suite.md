# Capture gui before unit suite

## Problem

Linux run `49217291960` passed the newly corrected first-map and several
focus checks, then stalled in a later layout test before it reached the GUI
capture step. A condition allowing capture after a failure cannot produce
images when the test command has not returned.

## Decision

Separate installation of the existing desktop test dependencies from unit
execution. Run the bounded fixture capture and upload its artifact first,
then run the unchanged unit suite. Both capture and unit steps use
`${{ !cancelled() }}` so a failure in either does not suppress the other's
diagnostic evidence. Keep source packaging after both checks.

## Affected paths

- `.github/workflows/packages.yml`: shared dependency preparation followed
  by capture/upload, then the unit test command.

## Constraints

- Preserve both failure gates. Neither capture nor tests use
  `continue-on-error`; any failure still fails the source job and prevents
  dependent native packaging and the release bundle.
- Do not weaken, skip or reorder individual unit assertions, change test
  dependencies, or restart cancelled work.
- Retain the capture's three-minute workflow limit, its internal stage
  watchdog, the separate review artifact and the release artifact allowlist.

## Verification

- Parsed the workflow YAML and confirmed the dependency, capture, upload and
  test order, both non-cancellation conditions, and the unchanged test command.
- Confirmed there are still four jobs, `package` still requires `source`,
  capture retains its timeout, and the bundle excludes `gui-review`.
- `git diff --check` passed for the workflow and this note.
- The next Linux runner must supply the independent image and unit results.
  This workflow change does not establish rendering or hardware behavior.
