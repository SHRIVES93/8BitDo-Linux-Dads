# Xbox button artwork

## Problem

The existing three-panel guide highlights two buttons for a Steam Input shortcut. Using it for the new default would teach the wrong gesture.

## Decision

Add a matching illustration of the controller powering on, connecting to its USB receiver and waiting for one tap of the center Xbox button. Keep the original artwork for the optional shortcut.

## Affected paths

`assets/8bitdo-linux-xbox-steps.png` is the new illustration for the README.

## Constraints

Preserve the three equal panels, pixel penguin and neon heart. Keep the blue X face button unlit. The package installer includes PNG assets with the documentation.

## Verification

Compared both images visually and verified the new PNG decodes at 2172 × 724. Only the center button has a highlight in the final panel. No hardware changes or tests.
