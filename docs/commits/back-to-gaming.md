# Back to gaming

## Problem

Players had to read through TV recovery and service details to find setup.

## Decision

Put setup first, keep the personal note and artwork, and ship task guides alongside existing URLs.

## Affected paths

README.md, docs, asset indexes, Makefile, CLI and desktop metadata, version and changelog.

## Constraints

Preserve old guides, USB wake caveats and the independent project disclosure.

## Verification

Staged make install in a temporary directory. Pandoc resolved 91 local references across ten pages.
