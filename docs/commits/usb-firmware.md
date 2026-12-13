# USB wake prerequisites

## Problem
Players can mistake a powered receiver or a Steam shortcut for a working wake signal.

## Decision
Start with firmware and port checks, then isolate receiver behavior with a keyboard.

## Affected paths
README.md and docs/wake.md

## Constraints
Firmware menus vary. Preserve the recorded receiver limitation and avoid blanket power changes.

## Verification
Checked the guide heading and display link locally. No physical suspend test performed.
