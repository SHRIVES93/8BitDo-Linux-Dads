# Complete installed docs

## Problem

Native packages omitted the architecture guide because the staging directory list had not grown with the active documentation. Linking the maintainer hub to that guide would leave an installed reader with a broken local destination.

## Decision

Include the architecture section in native staging and extend the existing installed-package smoke test to compare every active Markdown document against its installed copy. Future documentation sections now fail this real staging check if their installation is forgotten.

## Affected paths

`Makefile` stages the architecture directory. `tests/test_staging.py` verifies all active documents after `make install` alongside the existing installed CLI and Python-package checks.

## Constraints

Do not ship the historical commit/history archive as current guidance or change application paths, executable modes, service names or package identities. No release or new feature is announced.

## Verification

`python3 -B -m unittest discover -s tests -p test_staging.py -v` passed the complete native staging smoke test, including installed CLI commands, all current Python modules, and byte-for-byte active documentation. `git diff --check` passed.
