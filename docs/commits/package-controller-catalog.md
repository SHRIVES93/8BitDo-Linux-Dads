# Package controller catalog

## Problem

Controller photos could appear in a development checkout while disappearing
from a native or home installation. The catalog's provenance and third-party
attribution need to travel with the pictures, including during upgrades.

## Decision

Install the complete controller asset directory with native packages and copy
it into the staged home application before the installation fingerprint is
written. The existing whole-tree activation and rollback then cover photos
and their metadata together with the application. Source archives and the
Setup AppImage already use `git archive HEAD` and need no separate file list.

## Affected paths

- `Makefile`: install controller photos and provenance beside runtime assets.
- `packaging/home.py`: stage the entire controller asset directory.
- `tests/test_staging.py`: compare all installed catalog files and permissions.
- `tests/test_home_recovery.py`: check catalog replacement, rollback and
  modified-file protection.

## Constraints

Keep existing module discovery, private home installation settings and
rollback behavior. Do not add Pillow or a network requirement at runtime.
Keep the attribution and manifest with the manufacturer product photos;
this change does not grant a new license to those photos. No version bump,
stable promotion or new infographic is part of this development change.

## Verification

`/usr/bin/python3 -m unittest tests.test_staging tests.test_home_recovery
tests.test_appimage -v` passed all 15 tests without skips. This includes the
installed CLI outside the source tree, all asset bytes and permissions,
successful and failed home upgrades, edited-asset protection, removal and
the Setup AppImage dispatcher. `git diff --check` passed. Physical
controllers, Steam order and wake behavior are outside this packaging check.
