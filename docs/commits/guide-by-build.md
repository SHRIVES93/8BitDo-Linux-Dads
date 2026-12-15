# Find the guide for an installed build

## Problem

The download section sent readers of the native preview to browser instructions. Both builds can report 0.32.0.

## Decision

Identify the interface first. Keep the tagged guides together on the installation page and scope the browser service command to packages that include it.

## Affected paths

`README.md`, `docs/README.md`, `docs/getting-started/README.md`, `docs/getting-started/install.md`, `docs/user-guide.md` and `docs/appimage.md`.

## Constraints

Keep tagged releases intact, preserve the CLI aliases and retain the candidate checklist, physical test limits and personal sections.

## Verification

Checked `VERSION`, the current and v0.32.0 `src/button_buddy/cli.py` parsers and the linked tagged user guides. `python3 -B -m unittest discover -s tests -p test_documentation.py` passed three tests. No installation or physical hardware tests.
