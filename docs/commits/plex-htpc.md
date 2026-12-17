# Plex HTPC in Big Picture

## Problem

After opening Big Picture, players still have to add the Plex TV client
and map a controller themselves. A player who already has a shortcut may
need just the controls or missing artwork.

## Decision

Offer Review Plex HTPC separately from desktop preferences in the wizard
and Settings. Check the local Flatpak and native Steam library on demand.
Confirm each action, keep existing shortcuts, and let the player select
a local XInput template in Steam. Show the keys for manual setup and let
the player open Big Picture when ready.

## Affected paths

- `web/src/ConsoleSetup.tsx` and `PlexSetup.tsx` present the opt-in choices.
  Help, operation labels and the offline browser bundle follow the same flow.
- `browser_api._plex()` validates the request and rebuilds the review.
  `src/button_buddy/plex.py` checks the client, accounts and Flatpak source.
  `plex_shortcut.py`, `plex_art.py` and `plex_layout.py` manage the shortcut,
  locally rendered covers and Steam Input templates respectively.
- The user guide, setup reference, API and architecture trace the changes,
  requirements and undo. The Arch package lists Flatpak as optional.

## Constraints

Do not edit Steam files while the client is open. Check the selected account
and the current shortcut data again before saving. Preserve existing images,
user edits and unrelated binary entries. Back up existing shortcut files.
Keep the Steam layout selection, Plex sign-in and uninstall under user control.
Leave USB wake, login settings, Guide chords and the selected controller alone.

## Verification

All 28 tests in `python3 -B -m unittest discover -s tests -p 'test_plex*.py'`
passed with temporary Steam libraries and simulated Flatpak installation.
The documentation and Decky packaging checks passed. Read-only inspection
recognized an existing Linux Flatpak, its Steam shortcut and Plex keyboard map.

In `web/`, offline npm ci, npm run check, npm test and two identical npm run
build outputs passed. Firefox passed all 48 fixture tests plus a narrow-screen
check using Playwright routes for the static files. The workspace blocked
local HTTP listeners and Chromium startup. The same 11 files need formatting
on the base and this branch.

The full host run hit five blocked loopback tests and a read-only runtime
lock in the staged CLI test. All six reproduced on the unchanged base.
Test Flathub downloads, Steam template discovery, the shortcut and artwork,
controller navigation, playback and exit to Big Picture on a real desktop.
