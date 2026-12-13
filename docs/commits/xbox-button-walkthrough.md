# Xbox button walkthrough

## Problem

The only illustrated sequence showed Xbox + X. It was easy to miss that a single tap works after connection or to confuse the TV refresh with waking the PC.

## Decision

Put the three illustrated steps above the one-time setup instructions. Explain the first tap, subsequent Steam Guide presses and how to switch from automatic refresh. Keep the two-button illustration in a collapsed example with the manual binding.

## Affected paths

`README.md` covers the default controller gesture, setup, upgrade, hardware observations and optional Steam Input shortcut.

## Constraints

Preserve the distinction between the owner's display recovery report and a hardware test of this version. USB wake depends on hardware and firmware. Do not change app or Steam settings.

## Verification

Staged the documentation with make install in a temporary directory and rendered the Markdown with Pandoc in GitHub mode. All 50 distinct local references resolved, including heading links. Both PNGs matched the repository files. Reviewed the guide at phone and desktop widths in a local layout preview. No physical hardware test.
