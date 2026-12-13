# Bluetooth adapter roadmap

## Problem

Players who pair a controller with an 8BitDo USB adapter need to know whether the familiar 2.4 GHz receiver workflow is possible.

## Decision

Plan tests for both adapter generations. Check how Linux reports reconnects with the adapter still plugged in and how it maps the Guide button. Keep a manual shortcut for combinations that cannot signal a new connection.

## Affected paths

README.md and docs/roadmap.md.

## Constraints

Separate adapter pairing from direct Linux Bluetooth pairing. Verify wake from suspend independently. Preserve Steam Guide controls and existing 2.4 GHz behavior.

## Verification

Checked the five new internal links against their files and heading anchors. Reviewed the current reconnect watcher and both manufacturer product pages. No runtime changes or physical adapter trials.
