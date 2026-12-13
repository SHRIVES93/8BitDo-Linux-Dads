# Xbox + X in the README and display guide

## Problem

The two-button shortcut was hidden behind a disclosure in the README. Readers could miss how it helps if the TV loses the picture again.

## Decision

Show the comic beside the mapping instructions in both guides and describe the gesture in text. Link the original button diagram from the test step.

## Affected paths

`README.md` under Set up Xbox + X and `docs/display.md` under Map a controller shortcut.

## Constraints

The default remains one Xbox tap per connection. The manual shortcut refreshes the screens while Linux is awake. Opening Steam Big Picture after resume is a separate action.

## Verification

Rendered both packaged guides with Pandoc in GitHub mode after a temporary make install. All 51 local README references resolved and both comic references matched the source file. Checked the comic and instructions at phone and desktop widths. No controller or application behavior changed.
