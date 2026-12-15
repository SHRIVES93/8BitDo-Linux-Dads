# A wizard in the guides

## Problem

The guide index opens with a table of links. Readers coming from the
project home page leave the familiar penguin behind.

## Decision

Show the penguin researching a scroll by candlelight. Keep the first
setup link above the picture. Display the 960 × 480 JPEG at 480 pixels
wide with a caption and descriptive alt text.

## Affected paths

- `docs/README.md`
- `assets/guides/guide-wizard.jpg`

## Constraints

Keep the navigation table intact and the desktop sprite sheet unchanged.
The illustration serves as decoration and conveys no setup instructions.

## Verification

Inspected the exported JPEG and used the link parser from
`tests/test_documentation.py` to verify all 21 local destinations on
the index against the repository tree and the new image. No hardware
testing applies to this documentation change.
