# Ci gui review captures

## Problem

Font assertions alone cannot show clipped headings, inconsistent popup sizes,
or unreachable controls. The development environment cannot create the sockets
needed by Xvfb, so real rendered evidence must come from the existing Linux CI
runner. Adding review images to that workflow would also contaminate release
archives because its bundle step previously downloaded every artifact.

## Decision

Capture the real Tk application under Xvfb at desktop, calculated TV, 200% and
400% sizes using explicit simulated USB/Bluetooth devices. Include guided wake,
every Customize page, TV receiver popups, inline shortcut controls, testing,
Troubleshoot, System checks, the F1 guide and a real Tk confirmation dialog.
Guide captures follow keyboard focus to the text and page action as well as
the initial view, exposing horizontal and vertical reachability at high zoom.
The confirmation contains test text, closes through its No button and has a
bounded timeout; it never invokes the application's suspend action.
Save PNGs, an index and measured table font/column metadata as a separate
seven-day `gui-review` artifact.

Keep Pillow as a CI-only screenshot dependency. Isolate configuration in a
temporary directory, leave the application worker disabled, stub device and
service reads, and fail on an unexpected command or subprocess. Captures never
apply wake, pair devices, install packages, authorize, or suspend the runner.

The release bundle now downloads only the existing `source`, `deb`, `rpm`,
`arch` and `decky-plugin` artifacts. The v7 action uses Minimatch for its
documented `pattern` input; a brace allowlist excludes screenshots and any
future diagnostic artifacts while retaining the same distributable files.

## Affected paths

- `tools/capture_gui_review.py`: import-safe, fixture-only visual review command.
- `.github/workflows/packages.yml`: CI-only screenshot dependency, capture and
  upload steps, and explicit release artifact selection.

## Constraints

- Preserve the existing required jobs and permission scope. A capture failure
  fails the source job; partial images remain available for diagnosis.
- No app runtime dependency, automatic publication, image-generation service,
  real hardware data, system configuration change, or GUI action on import.
- Screenshots represent the actual application widgets with simulated input;
  they are not image-diff baselines or evidence of controller/TV compatibility.
- Review images remain outside `dist/`, checksums and published release assets.

## Verification

- Parsed and imported the helper with command execution and file writes mocked
  to fail. Import completed without creating a GUI or invoking either boundary.
- The `--help` path exits without GUI imports; workflow YAML parses and retains
  the four existing job definitions and isolated review artifact.
- Tested the release pattern with the repository's installed Minimatch module:
  all five existing artifact names match; `gui-review`, `linux-release` and
  `setup-appimage` do not.
- Confirmed the v7 implementation and pattern behavior against
  [the action source](https://github.com/actions/download-artifact/blob/v7/src/download-artifact.ts)
  and [Minimatch's brace documentation](https://github.com/isaacs/minimatch#features).
- Real captures require the Linux CI runner because local display sockets are
  unavailable. CI and independent visual review results will be recorded in the
  PR before release. No physical hardware outcomes are claimed.
