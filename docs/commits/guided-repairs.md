# Guided repairs

## Problem

A controller can report input while its TV watcher is stopped.

## Decision

Show the watcher separately from Steam and route each common failure to an appropriate review screen.

## Affected paths

Doctor, Troubleshoot, USB wake guidance, tests, diagnostics guide, version and changelog.

## Constraints

Keep checks local and read only. Never submit device identifiers or activate services from a diagnosis.

## Verification

Seven doctor tests passed, including missing tools, unrelated USB devices and service recovery suggestions.
