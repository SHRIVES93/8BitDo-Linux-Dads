# PudgyPad command

## Problem

Users need a pudgypad command without losing existing shortcuts or scripts.

## Decision

Install a third symlink and use its invocation name in CLI help and version output.

## Affected paths

Makefile, packaging/home.py, RPM spec, src/button_buddy/cli.py, staging, native smoke and recovery tests.

## Constraints

Keep both earlier commands, the package identity, existing journals and settings. Refuse unrelated files at the new path.

## Verification

Python unittest discovery for test_staging.py and test_home_recovery.py passed all 35 tests. Native package upgrades need CI. No physical hardware tested.
