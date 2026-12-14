# Automatic usb power on check

## Problem

Users had to identify their motherboard and BIOS and research manuals to
learn whether USB could start their PC after shutdown. The existing Linux
wake flag describes a device policy; it cannot establish S5 power-on support.
A receiver light or successful suspend test is also insufficient evidence.

## Decision

Read bounded, public DMI product, board and firmware fields automatically and
match the full vendor/model against an offline manufacturer-evidence catalog.
Distinguish documented motherboard support, an explicit manufacturer exclusion
and unknown support. Keep current BIOS settings unchecked and the selected
receiver unverified. Sources without a BIOS version range remain model-level
documentation; exact firmware/revision constraints can restrict a record
without guessing an ordering for vendor version strings.

Seed the catalog with MSI's 11 documented Z390 boards and 31 explicitly
excluded AMD-board models, Intel's four NUC 12 Extreme / Pro X kit variants
and their compute elements, ASRock 970 Pro3 R2.0, and Dell OptiPlex 5050.
Preserve ASRock/Dell keyboard, mouse and dedicated-port restrictions. Only
strip MSI's terminal board-code annotation under a matching MSI vendor; keep
the complete model variant and the original displayed DMI text.

Home and Customize show a shared, compact Power on after shutdown card with
detected hardware, BIOS, the assessment and the selected receiver's untested
state. Expanding it shows the manufacturer steps and an optional shutdown
test, without executing that test. Add the same assessment to doctor and
hardware power-on, including JSON. Unknown or excluded S5 support never
blocks the independent sleep-wake setup.

## Affected paths

power_on.py owns DMI reads, matching and the shared text report;
power_on_catalog.py owns manufacturer records and sources. hardware.py and
doctor.py expose the result through existing command/diagnostic paths and the
additive API 1 status response. gui/power_on.py is shared by WakeControls on
Home and Customize, with separate Troubleshoot and F1 explanations.

The power-on guide owns current evidence and extension rules. Existing wake,
diagnostics, user-guide and development pages link to it. Regression tests
exercise model variants, BIOS scope, unavailable input, privacy, independent
receiver state, diagnostic integration and real Tk zoom behavior. GUI capture
fixtures use synthetic hardware identity and include the new card at every
review size. Native/home packaging already copies these Python modules and
root-level guides through the existing staging rules.

## Constraints

No network queries, serial numbers, UUIDs, privileged fallback, BIOS writes,
firmware updates, shutdown commands or automatic hardware-test claims. Public
model/firmware fields remain local unless the user shares diagnostic output.
Missing, placeholder, invalid, unmatched, out-of-scope or overlapping records
remain unknown. Virtual-machine identifiers cannot certify a physical host.
Code and hardware evidence stay distinct; no generated artwork is warranted.

This is unreleased source after v0.32.0. Its fixed tag/assets and the host API
version remain unchanged. Future catalog additions need explicit S5 evidence
and must retain model, board revision, BIOS and peripheral limitations.

## Verification

/usr/bin/python3 -B -m unittest discover -s tests -q completed 501 tests:
461 passed and 40 display-dependent tests skipped in this executor. The
headless cases cover public-field reads and bounds, control/placeholder
rejection, positive and negative exact-model matches, vendor-scoped MSI
suffixes, similar unlisted variants, unknown/virtual systems, conflicting
records, exact BIOS and board-revision scope, independent Linux wake flags,
CLI/doctor/API behavior, and disclosure/selection without commands or writes.
The suite also exercises installed native staging and documentation links.

git diff --check passed. The hardware power-on --help CLI dispatch was checked
from the checkout. Independent code/evidence review found no blocking issue.
This executor cannot create an X display socket, so the existing required
GitHub Xvfb source job remains the gate for real Tk regressions and review
captures, including 100%, TV, 200% and 400% scaling. No physical motherboard,
firmware, receiver, shutdown power-on or BIOS-setting result is claimed.
