# Check guide sections

## Problem

A renamed heading can strand readers even when the linked file still exists.

## Decision

Check local section links on the same page and across guides. Include contributor and agent entry points in the existing documentation test.

## Affected paths

`tests/test_documentation.py` adds `section_ids` and extends `DocumentationTests`. The development guide describes the check.

## Constraints

Cover the plain headings and HTML anchors used here. Skip external URLs, fenced examples and historical notes. No network calls or new dependencies.

## Verification

`python3 -B -m unittest discover -s tests -p test_documentation.py` passed all three tests. Temporary fixtures caught missing headings on the same page and another page. Hardware was outside this check.
