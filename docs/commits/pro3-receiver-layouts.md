# Pro 3 receiver layouts

## Problem

Steam can report different controller names across starts. A one-time input change leaves the next login unpredictable. The single legacy TV watcher may already belong to another controller.

## Decision

Create an opt-in Xbox-compatible virtual pad with either face layout. Route fresh Home-first chords to suspend and TV recovery. Keep the exact port, receiver ID and layout in a separate user service. Check its live input status and undo a failed activation. Reuse reviewed browser operations and mark prior layout-dependent test results stale.

## Affected paths

The pro3 and pro3_input modules own the service and input lifecycle. cli.py registers the worker and removal command. browser_api.py and docs/development/browser-api.md define check and apply. quicksetup.py preserves the other watcher. verification.py includes live layout context. Tests live in test_pro3.py, test_pro3_input.py and test_quicksetup.py.

## Constraints

Require one physical gamepad, matching Pro 3 product, port and USB ID, and an active local desktop. Do not change firmware, device permissions, Steam files or USB wake policy. A generic Switch device has insufficient identity. Raw HID can bypass a Linux input grab. The virtual pad omits feedback and extended controls.

## Verification

Ran the dependency, Pro 3 input and service, browser API, quick setup, verification, reconnect, Guide, profile, Steam and shortcut unittest modules with isolated HOME and TMPDIR. 218 passed and one skipped. Cases include both layouts, fresh chords, loss of input, login retries, a failed reload, rollback, offline removal and coexistence with an existing receiver. Physical input, systemd on a real gaming desktop, Steam, reboot, suspend, HDMI and audio still need testing.
