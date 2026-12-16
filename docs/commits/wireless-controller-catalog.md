# Find Bluetooth controllers by model

## Problem

The picker lacked Nintendo Switch Online models and several Bluetooth pads
that can pair with an adapter. A player could only save a generic label.

## Decision

List the model and controller wake key to try, distinguish pairing from PC
wake, and use the built-in fallback where no local photo exists. Keep each
new connection unverified pending repeat physical trials.

## Affected paths

See `src/button_buddy/controller_catalog.py`, the assets README and
`tools/controller_guide.py`. The guide and browser API tests cover models
without images.

## Constraints

Keep existing IDs, finishes and verification evidence. Matching a model
never selects a device or changes a wake setting.

## Verification

116 catalog, controller guide, profile and browser API tests passed locally.
Adapter pairing, reconnect, wake, picture and audio still need hardware.
