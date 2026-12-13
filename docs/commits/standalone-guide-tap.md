# Standalone guide tap

## Problem

The receiver reconnect and the intended TV refresh can be separate actions. The player wants a standalone Xbox tap after the dongle connects.

## Decision

Read only matching physical Linux joystick nodes, resolve BTN_MODE from the kernel map, ignore initial state and combinations, then refresh on release. Close the handle after one successful action per connection.

## Affected paths

src/button_buddy/guide_button.py, reconnect.py, tests/test_guide_button.py and docs/reconnect.md.

## Constraints

Do not grab input, alter Steam bindings or act on the virtual controller. Previews and inactive sessions must never change the display. USB wake policy stays unchanged.

## Verification

Six synthetic joystick tests passed, including startup, button combinations, node reuse and hotplug. Linux headers confirmed ioctl 0x84006a34 and eight-byte events. The local suite ran 108 tests with 11 graphical skips. The new reader needs a physical trial.
