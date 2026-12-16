# Launch from a selected gamepad after suspend

## Problem

Some pads lack Home. Acting on every new input can also interrupt a game or
trigger on resume from an unrelated device.

## Decision

Give each profile optional controller actions. Compare physical inputs
across a paired logind sleep and resume, wait for a stable new connection
and check the active desktop. Run one DPMS and Steam routine. Keep optional
held shortcuts in the user listener and discard incomplete holds on sleep.

## Affected paths

`session.listen`, `controller_wake.match`, `pad_shortcuts` and the existing
Guide reader handle input. The profile API validates opt-ins and
`verification.py` separates evidence by model and method. See the event
map and browser API reference under docs.

## Constraints

Defaults and existing label formats remain valid. No label changes a USB
wake flag. Preserve Steam client preferences and avoid an HDMI mode cycle.
A reconnect after another source woke the PC can still match.

## Verification

344 focused host tests passed in an isolated home including 15 controller
resume cases and 16 shortcut cases. Confirm actual suspend, timing,
reconnect, display, Steam and audio on hardware.
