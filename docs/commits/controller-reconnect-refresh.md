# Refresh on an 8BitDo gamepad reconnection

## Problem

A supported receiver removes its gamepad input when the controller turns off. Requiring Xbox + X after every reconnection adds an extra couch action.

## Decision

Watch the selected physical 8BitDo input instances from procfs. Debounce reconnects, suppress startup and use a ten-second cooldown. An optional separate user service performs the existing DPMS refresh in the active desktop. Expose explicit enable and stop controls in USB & receiver.

## Affected paths

reconnect.py, CLI, USB page, reconnect and staging tests, README and reconnect/removal guides.

## Constraints

Default to previews. Never send Steam keyboard input or claim hardware wake. Preserve the existing shortcut and resume service. Reconnection support depends on the receiver exposing input removal.

## Verification

The owner confirmed a manual reconnect watcher works for 2dc8:2031 on CachyOS. Nine isolated reconnect tests and the staging test passed locally. Full discovery passed 76 tests with nine Linux display skips. Linux CI will validate the desktop and packaged copies. The new packaged watcher has no physical field result yet.
