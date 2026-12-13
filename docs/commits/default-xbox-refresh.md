# Default xbox refresh

## Problem

Quick setup refreshed as soon as a receiver connected. The requested sequence is to connect first and then press Xbox by itself.

## Decision

Make the standalone Xbox tap the default for the CLI and desktop. Verify button availability, recognize older generated units and preserve their exact files for rollback. Offer automatic connection refresh separately.

## Affected paths

Quick setup, reconnect commands, USB and setup panels, the Flatpak checklist, README, setup and controller guides, trigger and migration tests.

## Constraints

Keep the manual Steam Input shortcut optional. Preserve custom services, USB wake policy and firmware settings. Do not refresh merely because the controller connects in the default mode.

## Verification

python3 -B -m unittest discover -s tests ran 111 tests. All 100 runnable tests passed, with 11 graphical skips. Coverage includes migration, rollback, unavailable Guide input and explicit connection mode. Real hardware testing remains pending.
