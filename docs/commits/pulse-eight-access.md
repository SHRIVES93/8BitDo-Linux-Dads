# Pulse-Eight serial access

## Problem

A USB adapter can appear in Linux while access to its serial device remains restricted to a group the desktop user does not belong to. This prevents the first live test.

## Decision

Offer a printable udev rule and show installation instructions only on a serial access error. Use the same vendor and product IDs as discovery. Scope access to the active local user through uaccess and document how to remove the rule.

## Affected paths

`src/button_buddy/cec.py`, `tests/test_cec.py` and `docs/hdmi-cec.md`.

## Constraints

Never run a privileged command from PudgyPad, replace an existing rule or grant access to unrelated serial devices. Installing the optional rule is a separate system change.

## Verification

All 214 targeted tests in the manual HDMI Slap suite passed, including the offline rule and permission error. Piped `./bin/8bitdo-linux cec udev-rule` into a temporary file with `dd conv=excl`, verified a repeat write failed without altering the file, and ran `udevadm verify` on that file successfully. Python 3.15 in CI exposed that the test mixed unrelated warnings into the rule. Capture standard error separately and check the exact standard output. No system rule installed. Physical access still needs a test with the adapter.
