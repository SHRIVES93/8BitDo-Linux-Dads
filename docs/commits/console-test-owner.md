# Console setup test ownership

## Problem

Seven console tests stopped at the operation store’s ownership check on
hosted runners. The fixture impersonated UID 1000 while the temporary
files belonged to the real runner.

## Decision

Keep the real user identity for the disposable configuration and operation
store. Continue to simulate the desktop, KDE commands and Steam availability.

## Affected paths

`tests/test_console_setup.py` removes the two UID replacements in
`ConsoleTests.setUp()`.

## Constraints

Keep all application-side ownership, review and confirmation checks in place.

## Verification

All 16 tests passed with
`python3 -B -m unittest discover -s tests -p 'test_console*.py'`.
The hosted browser job already passed 90 Chromium and Firefox cases on
the same web bundle. The corrected fixture still needs the hosted Python
and packaging checks.
