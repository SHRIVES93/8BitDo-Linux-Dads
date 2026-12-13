# Wake gaming PCs over Ethernet

## Problem
The tested receiver could leave the PC asleep and force a trip to the power button.

## Decision
Document a persistent NetworkManager profile, Home Assistant button and reusable script.

## Affected paths
README.md, docs/wake.md and docs/wake-on-lan.md

## Constraints
Assume wired Ethernet and an independent Home Assistant host. Test S5 separately.

## Verification
Checked the official integration and NetworkManager references, parsed the YAML,
checked shell syntax and verified guide links. No live network or hardware test.
