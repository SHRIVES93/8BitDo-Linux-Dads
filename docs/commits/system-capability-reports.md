# System capability reports

## Problem

Existing reports describe one controller and its suspend trials. They cannot
describe a complete PC's independent network wake, USB standby power and wake,
CEC actions or a physical remote, and combining successes from different
configurations would make a whole-build recommendation unreliable.

## Decision

Add a separate versioned manual system-report format with exact model/version
context, one configuration snapshot, independent BIOS/OS/add-on change flags
and untested outcomes by default. Keep sleep and shutdown separate, distinguish
USB power from input wake, and name each CEC action. Require observations for
working/intermittent/failed results and affirmative documentation for explicit
unsupported claims, without deriving an overall compatibility rating.

Expose private exclusive draft creation and validation through the hardware
CLI. Keep the old controller format and history unchanged. Expand contribution
guidance and the issue template, and retain the maintainer's partial December
14 WOL observations without publishing addresses or claiming the chosen remote
has worked.

## Affected paths

`system_report.py` owns the bounded schema, defaults, validation and private
file creation. `hardware.py` adds `system-new` and `system-check`, including an
explicit `--require-result` contribution check. Unit and installed-CLI tests
cover the format. Hardware notes, CONTRIBUTING and the configuration issue
template explain manual editing, evidence and review.

## Constraints

No host scanning, raw log capture, network traffic, sleep/shutdown test, automatic
upload or catalog promotion. Unknowns stay unknown. Prechecks cannot become
observed wake results. Reject unexpected/duplicate fields, overlong data and
common private address patterns; manual review still owns privacy and truth.
URLs belong in the issue body alongside a manual/page reference in the JSON.
Retain old reports and support-export behavior.

## Verification

The focused system/controller report suite passed 28 tests, including privacy
filters, independent outcomes, evidence requirements, backward compatibility,
exclusive mode-0600 creation and CLI behavior. Installed CLI staging exercises
the new commands away from the source tree. The integrated Python suite passed:
799 collected, 61 environment-dependent skips, no failures. Documentation link
checks and `git diff --check` pass. These checks validate software behavior;
they do not establish a working PC, controller, network or CEC configuration.
