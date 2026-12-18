# Check firmware and open the official updater

## Problem

A wireless controller, bundled receiver and standalone adapter may each
need different firmware. The USB release number and the model label cannot
establish which version is installed.

## Decision

Read a saved connection on request in the controller editor or the last
setup step. Accept a unique 8BitDo fwupd reading or a direct Bluetooth
Device Information firmware string. Leave release selection and installation
to the manufacturer. Keep the links available when a local check fails.

## Affected paths

The read action lives in src/button_buddy/browser_api.py, firmware.py and
bluetooth.py. The panel lives in web/src/Wizard.tsx, App.tsx and styles.css
with its offline build in web/dist. Tests cover both local readers and
the browser flows in tests and web/e2e. See the user guide, browser API
and architecture event map.

## Constraints

Check the saved profile revision before and after reading. Suppress ambiguous
and disconnected devices. Never read a paired pad through its USB receiver.
Keep raw inventories, identifiers and firmware readings out of saved results.
Use fixed vendor links without query parameters or referrers.

## Verification

358 focused Python tests, four documentation checks, local TypeScript
checks and four simulated firmware flows passed. The packaged browser
wake flow passed. The firmware daemon was inaccessible during a local
check, which returned unavailable. Live readings still need hardware tests.
