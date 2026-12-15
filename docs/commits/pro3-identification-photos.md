# Identify the Pro 3 and its controls

## Problem

The model name includes Bluetooth even for receiver setup. Readers need to recognize the correct picker entry, find the rear switch and distinguish Home from Start before testing shortcuts.

## Decision

Show the existing orange picker photo and the manufacturer’s gray three-view PNG at the relevant steps. Link to the product, manual, rear photo and FAQ. Reference the installed catalog from the packaged documentation so the photos work offline.

## Affected paths

- `docs/controllers/pro3.md`
- `assets/guides/README.md` and `assets/guides/pro3-views.png`
- `Makefile` and `tests/test_staging.py`

## Constraints

8BitDo retains its photo rights. Color and appearance do not establish a USB identity or prove hardware support. The receiver instructions remain experimental.

## Verification

All 25 focused staging, documentation and Pro 3 tests passed. Two installs with an alternate prefix preserved the 11 local links from the guide and credits. The new PNG matches its recorded SHA-256. Physical verification remains open.
