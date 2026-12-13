# Separate desktop panels

## Problem

The single desktop module combined controls, package installation, both transport pages, resume preferences and the three-step TV shortcut flow. Adding another walkthrough there would make each of those features harder to review.

## Decision

Keep App, launch and the worker in the package entry point. Separate common controls, CLI calls, device pages and resume options from the dependency and shortcut wizards. Move the two backend mocks to the modules that own their calls.

## Affected paths

The former gui.py becomes the gui package. The dependency and shortcut GUI tests patch the same backends through their new modules.

## Constraints

Keep the existing tab order, keyboard choices, clipboard behavior and dialogs. Package staging must include every Python file under gui.

## Verification

The local import and global name checks passed for every GUI module. Running `python3 -B -m unittest discover -s tests` found 42 tests, with 36 passed and six Linux display tests skipped on macOS. The Linux virtual display job covers those widgets. Hardware was unavailable.
