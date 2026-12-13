# Wake button

## Problem

When USB wake fails, players need a way to wake the basement PC without reaching for a phone.

## Decision

Plan a physical button prototype with a local wake packet, printable enclosure and explicit wake tests.

## Affected paths

README.md, docs/roadmap.md.

## Constraints

Keep the Home Assistant guide usable independently. Distinguish sending a packet from confirming wake.

## Verification

Staged make install in a temporary directory and checked links, images and anchors with Pandoc in GitHub Markdown mode. 12 pages, 125 local references OK. No hardware tests for this documentation change.
