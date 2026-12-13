# Retire flatpak checklist

## Problem

The separate Flatpak guide repeats the desktop onboarding in a second GTK application. It only copies commands, yet needs its own runtime, package metadata, build job and instructions.

## Decision

Retire the checklist code and build. Keep its documentation URL as a migration notice with the exact uninstall command and links to the host app and offline help. Keep old release artifacts and historical notes intact. Remove the retired artifact from publishing instructions and describe the required checks for the remaining products.

## Affected paths

`packaging/flatpak/` and its two artifact-specific tests are removed. `.github/workflows/portable.yml` now builds only Setup AppImage. `docs/flatpak.md`, `docs/publishing.md` and `CONTRIBUTING.md` explain migration, publication and the remaining build gates. Current onboarding links are consolidated in the accompanying documentation changes.

## Constraints

Native and Flatpak Steam support, the installed host app, saved settings, native package formats and Setup AppImage remain supported. The repository's obsolete `flatpak-guide` required check must be removed as part of retiring this artifact; all remaining required jobs and the bundle's explicit Decky success gate remain enforced. This cleanup does not announce or publish a version.

## Verification

All four `test_steam.py` tests passed, including selecting the running Flatpak client over the native launcher. Parsed the remaining AppImage workflow with PyYAML and verified its build and artifact upload are unchanged. `git diff --check` passed after removing a trailing blank line. Full integration and remaining package checks run on the PR; the live ruleset change is verified before merge.
