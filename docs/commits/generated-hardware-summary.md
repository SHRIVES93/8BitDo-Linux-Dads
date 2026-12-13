# Generated hardware summary

## Problem

The controller summary repeated the offline compatibility catalog, and maintainers had to copy the same table by hand after reviewing a field report. The existing catalog test detected drift but did not provide a way to repair it.

## Decision

Generate the marked summary in the controller guide with the existing compatibility.matrix renderer. A small standard-library tool updates only that block or checks it without writing. Keep detailed observations and conflicting hardware results in the evidence notes.

## Affected paths

tools/hardware_docs.py, tests/test_hardware_docs.py and docs/controllers/README.md. The app catalog and its existing renderer remain unchanged.

## Constraints

Keep all surrounding prose and historical observations. Import only the compatibility data module; do not initialize the app or require GUI packages. Missing, duplicate or reversed markers stop generation. This is an internal documentation-maintenance change, with no new user-facing feature or release announcement.

## Verification

python3 -B -m unittest discover -s tests -p 'test_hardware*.py' passed 11 tests, including stale-check non-mutation, generated-block boundaries and the existing app/documentation equality check. python3 tools/hardware_docs.py check passed. git diff --check passed. No physical controller behavior changed or was tested.
