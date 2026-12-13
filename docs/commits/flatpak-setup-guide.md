# Offer a sandboxed controller setup guide

## Problem

The full helper needs host facilities for controller discovery, package installation and wake policy. A Flatpak requesting unrestricted host execution would defeat that separation.

## Decision

Ship a GTK checklist with commands that users can copy to a host terminal. Request only the Wayland socket and identify the separate host requirement in the app, metadata and guide.

## Affected paths

`packaging/flatpak/`, `tests/test_flatpak.py`, `docs/flatpak.md` and the flatpak-guide job of `.github/workflows/portable.yml`.

## Constraints

The guide cannot perform host operations or detect the desktop's connected hardware. Target GNOME runtime 50. Marketplace distribution requires a separate review.

## Verification

Two tests passed with `python3 -B -m unittest discover -s tests -p test_flatpak.py`. The build script passed `bash -n`. Linux CI handles GTK, desktop-file validation, AppStream validation, building and installing the bundle. This Mac lacks Flatpak and a Wayland session. Physical hardware and clipboard behavior remain unverified.
