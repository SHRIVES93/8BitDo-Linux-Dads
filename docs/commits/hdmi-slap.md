# Hdmi slap

## Problem

A screen refresh cannot recover the TV input after an Apple TV takes over.

## Decision

Plan an opt-in, single CEC announcement per shortcut press and link the test scenario from the README.

## Affected paths

README.md, docs/roadmap.md, docs/README.md.

## Constraints

Keep the existing refresh available. A CEC request does not prove the TV switched.

## Verification

Staged make install in a temporary directory and checked links, images and anchors with Pandoc in GitHub Markdown mode. 12 pages, 119 local references OK. No hardware tests for this documentation change.
