# Show diagnostics in Setup

## Problem

Investigating session and receiver support required switching to a terminal.

## Decision

Add an explicit compatibility button that runs the existing local doctor command on the desktop worker and presents a read-only report.

## Affected paths

src/button_buddy/gui/guide.py, tests/test_setup_guide.py, README.md and docs/setup.md.

## Constraints

Do not start probes automatically or make changes to the PC.

## Verification

All six diagnostic tests and two setup-state tests passed. The three widget checks require the Linux display job.
