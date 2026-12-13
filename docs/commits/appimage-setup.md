# Deliver the home installer as a Setup AppImage

## Problem

A Plasma shortcut pointing inside a temporary AppImage mount stops working after the image closes.

## Decision

Ship the committed installer with a checksummed x86-64 runtime. Dispatch setup explicitly and open the permanent home or native installation for persistent operations.

## Affected paths

`packaging/appimage/`, `tests/test_appimage.py`, `docs/appimage.md` and the appimage job of `.github/workflows/portable.yml`.

## Constraints

Keep systemd and desktop tools on the host. Require consent for a fresh home installation. Avoid mixing native and home installations.

## Verification

Both dispatcher tests passed with `python3 -B -m unittest discover -s tests -p test_appimage.py`. Both shell files passed `bash -n`. The Linux packaging job checks the runtime and executes extracted commands. Linux execution and physical TV testing were unavailable on the development Mac.
