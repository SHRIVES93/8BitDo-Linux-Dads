# Dad mode

## Problem

Players had to search the technical tabs to get back to setup.

## Decision

Give setup a permanent Home, put the existing controls under Customize and add a Troubleshoot page.

## Affected paths

Desktop navigation, setup guide, Flatpak checklist, player guides, version, changelog and GUI tests.

## Constraints

Keep the CLI, optional manual tour, no-write preview and existing Steam bindings.

## Verification

Local suite ran 114 tests with 102 passing and 12 display skips. Added virtual desktop coverage for all three pages and eight portraits.
