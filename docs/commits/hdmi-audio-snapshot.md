# Check picture and sound after resume

## Problem

The TV picture can return while HDMI audio still fails. Running
another refresh changes the conditions the user wants to inspect.

## Decision

Add a manual check in Picture & sound and a matching terminal command.
Read HDMI status and selected journal events from the current boot.
Show counts and last local times for a 15-minute window. Indicate
partial or unavailable sources and leave the user's observations intact.

## Affected paths

See `src/button_buddy/display.py`, `display_diagnostics.py` and
`browser_api.py`. The panel in `web/src/Wizard.tsx` ships in
`web/dist/assets/app.js`. Tests live in `tests/test_display_diagnostics.py`,
`tests/test_browser_api.py` and `web/e2e/`. See `docs/display.md` and
`docs/development/browser-api.md` for usage and the API contract.

## Constraints

No automatic journal access, elevated permissions, display actions,
audio changes or raw log output. Error timing alone cannot identify
the cause, a specific audio output or what the user saw or heard.

## Verification

212 focused Python tests passed, including simulated connector states,
journal limits, missing tools, malformed records, redaction and the
browser read boundary. Browser coverage checks explicit invocation
without a display or sleep action. No new physical refresh was run.
