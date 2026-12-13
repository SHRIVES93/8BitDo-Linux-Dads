# Desktop compatibility report

## Problem

Users investigating a blank TV or an unresponsive controller had to combine
several local checks. Sharing their raw output could reveal account names,
paths or personal device identifiers.

## Decision

Provide a read-only doctor command with matching text and JSON reports.
Allowlist desktop and distribution labels, reuse USB discovery and report
only model IDs and capability flags. Keep unknown results distinct from
empty hardware lists and offer next steps specific to the detected session.

## Affected paths

The CLI registers doctor.register. The doctor module builds the report,
tests/test_doctor.py exercises the command and docs/diagnostics.md explains
how to interpret it.

## Constraints

Never trigger pairing, suspend, display changes, service activation or
package installation. Keep subprocesses local and bounded. A USB wake
policy alone cannot establish that the computer will wake.

## Verification

Ran python3 -B -m unittest discover -s tests on macOS. All six diagnostic
tests passed with mocked Linux sessions, including GNOME, Plasma Wayland,
Plasma X11, failed probes and a pre-existing Steam hook. The full suite
ran 48 tests with six GUI skips and no failures. Physical USB receivers,
Bluetooth pairing and HDMI recovery remain unverified.
