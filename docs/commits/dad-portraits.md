# Dad portraits

## Problem

The app only had one portrait for every step.

## Decision

Ship a shared sprite sheet for setup and play, and feature the family in the community section.

## Affected paths

assets/mascot, gui/mascot.py, README, native and home packaging and staging tests.

## Constraints

Retain the original icon and use only Tk to load the artwork.

## Verification

Native staging and all nine home recovery tests passed. Confirmed the package resolves the image.
