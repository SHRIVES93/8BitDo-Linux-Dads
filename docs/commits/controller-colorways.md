# Register controllers by model and colorway

## Problem

An edition appeared as a separate device. Players had to search twice
for the same hardware, and a personal label color could not describe
the controller finish or show which setups were verified.

## Decision

Register named finishes under stable model IDs. Share the recorded
XInput setup across finishes on the Pro 3 and Ultimate 3-mode.
Filter on the model's documented evidence and retain the original
Rare photo, guide and profile identity. The native picker and browser
API consume the same registrations.

## Affected paths

The catalog, profiles, browser API, static assets and native Home
implementation live under `src/button_buddy/`. Their regressions are
in `tests/`. See `tools/controller_guide.py`, `tools/capture_gui_review.py`,
`assets/controllers/README.md`, `docs/development/browser-api.md`
and `docs/pudgy-approved.md` for capture, attribution and evidence.

## Constraints

Keep different hardware variants distinct. A colorway cannot grant
device permissions, set wake policy or pick a USB or Bluetooth target.
Read old labels in memory and persist changes only on an explicit save.
The original label color provides no evidence about the physical finish.

## Verification

259 focused tests passed locally. All 100 finishes across 29 models
round-tripped in temporary storage. Migration on an isolated pair of old
profiles preserved bindings, labels and Steam observations. Tests cover
invalid combinations, independent photos and guide matching. Linux CI
runs the native GUI checks with a virtual display.
