# Nintendo classic controllers

## Problem

The existing reconnect watcher selects 8BitDo USB devices and cannot assume every controller has an Xbox button.

## Decision

Plan per-model Bluetooth and Steam checks with an optional shortcut for classic controllers.

## Affected paths

README.md, docs/roadmap.md.

## Constraints

Preserve game bindings and keep physical wake evidence separate from pairing.

## Verification

Staged make install in a temporary directory and checked links, images and anchors with Pandoc in GitHub Markdown mode. 12 pages, 120 local references OK. No hardware tests for this documentation change.
