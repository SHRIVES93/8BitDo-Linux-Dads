# Clarify mode save help

## Problem

The offline After resume topic claimed saving a mode-switch preference tested
the display immediately. The save callback instead calls display.cycle with its
default apply=False, which validates and previews the selected modes.

## Decision

Describe saving as validation and direct the player to the existing Test resume
actions control for an intentional trial. Correct the explanation without
changing settings persistence, display behavior or confirmations.

## Affected paths

gui/user_guide.py: TOPICS["After resume"], One TV refresh is enough.

## Constraints

Keep the display/audio warning and existing explicit test. Do not change runtime
semantics to make an inaccurate help sentence true. This is an offline-help
correction, not a new feature or release announcement.

## Verification

Checked gui/settings.py ResumePage.save against display.py cycle: save omits
apply, and cycle returns after preview when apply=False. Display refresh during
resume supplies apply=True. git diff --check passed. No runtime or test behavior
changed, so no additional test run was needed for this prose correction.
