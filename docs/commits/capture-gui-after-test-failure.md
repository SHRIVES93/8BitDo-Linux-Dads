# Capture gui after test failure

## Problem

The source job stops its ordinary steps after a test failure, so layout
assertions can fail without producing the real-widget screenshots needed
to inspect the problem. The newly diagnosed geometry loop also shows why
the capture command must have its own bounded runtime.

## Decision

Run the existing GUI capture step whenever the job has not been cancelled,
including after a test failure. Limit that step to three minutes. Keep the
existing unconditional artifact upload so partial captures remain available
when the capture itself fails or times out.

## Affected paths

- `.github/workflows/packages.yml`: capture-step condition and timeout.

## Constraints

- Do not use `continue-on-error` or change test assertions. An earlier test
  failure still fails the source job and blocks the release bundle.
- Do not resume a cancelled job or extend the capture runtime indefinitely.
- Keep fixture-only capture, the seven-day `gui-review` artifact and the
  release artifact allowlist unchanged. Review images stay outside release
  files and checksum manifests.

## Verification

- Parsed the workflow YAML and confirmed the capture condition is
  `${{ !cancelled() }}`, the step timeout is three minutes, and neither the
  test nor capture step uses `continue-on-error`.
- Confirmed the screenshot upload still uses `always()` and the bundle still
  selects only `source`, `deb`, `rpm`, `arch` and `decky-plugin` artifacts.
- `git diff --check` passed for the workflow and this note.
- The next Linux workflow run will verify capture availability after the
  test step; this configuration change does not establish a layout fix or
  a hardware test result.
