# Test rollback with the installed launcher

## Problem

Unit tests substitute the command during activation. That could miss breakage inside the staged Python application.

## Decision

Have the simulated user manager reject one restart and let the real installer recover. Confirm that settings, the command and a personal TV script survive. Exercise removal after another offline update.

## Affected paths

tests/dependencies-smoke.sh

## Constraints

Keep the test in disposable Docker containers. Never suspend or change a physical display.

## Verification

The script passed bash -n. Nine recovery tests passed locally. Linux package checks exercise the full sequence.
