# Runner-owned operation fixture

## Problem

The source and Python 3.15 CI jobs failed the real API receipt integration while
other tests passed. ApiTests forced both user IDs to 1000, but GitHub runner
files belong to its actual account. Since os is shared across modules, this also
changed the operation ledger's owner check and correctly rejected its own files.

## Decision

Use the actual non-root account identity in the API fixture. Keep root/user
validation cases controllable through the existing mocks, and skip only the
real receipt-filesystem integration when the process is actually root, which
the product intentionally does not authorize. Include the returned error in the
success assertion to make any later storage failure immediately diagnosable.

## Affected paths

tests/test_api.py and this context note.

## Constraints

Production authentication, file ownership, permissions and ledger behavior are
unchanged. Do not weaken those checks to accommodate a fixture assumption.
The persistence test still uses real private files and verifies no action replay.

## Verification

Read PR 36 source job 151707548722 and Python 3.15 job 151707549027: both failed
only the first receipt assertion. Reproduced operation_store_unavailable by
making the fixture identity differ from its actual temporary-directory owner.
All 30 API/session-guard tests pass after matching the real account. Native
jobs in that run were skipped because source failed; AppImage, Decky and commit
context succeeded. Hosted reruns must confirm the corrected runner identity.
