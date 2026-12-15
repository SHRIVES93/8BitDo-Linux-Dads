# Current host contracts

## Problem

Implementation details were mixed with comparisons between interfaces.

## Decision

Connect the browser and Decky entry points to their actual host services, protocol contracts and recovery paths so maintainers can trace a request from the UI to a test.

## Affected paths

- `assets/branding/README.md`
- `assets/mascot/README.md`
- `docs/architecture/README.md`
- `docs/decky.md`
- `docs/development/browser-api.md`
- `docs/development/browser-service.md`
- `docs/development/companion-api.md`
- `docs/development/operation-records.md`
- `docs/development/release-infographics.md`
- `packaging/README.md`
- `web/README.md`

## Constraints

Preserve wire names, paths, permissions, installer dependencies and the labels that appear in the shipped controls.

## Verification

`python3 -B -m unittest discover -s tests -p test_documentation.py` passed all 3 tests. No hardware tests were run.
