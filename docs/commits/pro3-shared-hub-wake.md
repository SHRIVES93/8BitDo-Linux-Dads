# Pro 3 shared hub wake

## Problem

The direct Pro 3 switched USB IDs when the pad connected, with no receiver
wake switch in either state. One PC resumed during a temporary root hub
test. Enabling wake for other ports needs a separate, informed choice.

## Decision

Offer a reviewed, persistent setting for the selected receiver’s USB 2
root. Warn that other devices could wake the PC. Keep one rule and first
original value per matching PCI xHCI controller, independent of receiver ID
and bus number. Allow restore without the dongle. Recheck live hardware
and ownership under the wake lock, roll back failures and verify both
the rule and the live switch.

## Affected paths

`src/button_buddy/wake_helper.py` owns shared_request and the transaction.
`src/button_buddy/browser_api.py` handles discovery and review. The wizard
and device types live in `web/src/Wizard.tsx` and `web/src/types.ts` with
the updated bundle in `web/dist/assets/app.js`. Regressions cover both
Python modules in `tests/test_usb_wake.py` and `tests/test_browser_api.py`
and the UI in `web/e2e/fixture.ts` and `web/e2e/pro3.spec.ts`. The Pro 3
guide, user guide, wake reference and browser API explain the new option.

## Constraints

Require a direct, named Pro 3 to enable. Leave receiver and external hub
policies, firmware and the host controller alone. Restore only a matching
root with an intact rule. A successful readback does not prove physical wake.

## Verification

All 94 local browser API and USB wake tests passed. They include changed
hardware, simulated bus renumbering, two receivers, both original values,
unplugged restore and failed reloads. udevadm verify accepted the generated
rule. The Wizard transform reproduced the prior bundle section byte for
byte. Node syntax and Git whitespace checks passed. CI runs the full build
and browser tests. A physical reboot and wake with this build remain untested.
