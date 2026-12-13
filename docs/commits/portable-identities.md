# Keep the Wayland guide separate from the host app

## Problem

Sharing the native AppStream identifier could make a read-only setup guide look like a replacement for the host utility.

## Decision

Give the companion a distinct .Guide ID and document both download paths. Keep the original ID for the full Linux utility.

## Affected paths

packaging/flatpak, tests/test_flatpak.py, portable.yml, README.md, docs/flatpak.md and docs/publishing.md.

## Constraints

Do not grant the guide host shell, home or device access. Distribute the two packages independently.

## Verification

Both AppImage dispatcher tests and both Flatpak metadata tests passed locally. The bundle and graphical smoke tests run in the portable Linux workflow.
