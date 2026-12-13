# Display save preview guide

## Problem

The player guide said saving a resolution-cycle preference tests the switch immediately. The GUI instead calls display.cycle without apply=True, so it validates the selected output and timing and produces a preview before saving.

## Decision

Describe saving as validation. Keep the next instruction's explicit Test resume actions control as the way to execute the saved actions now, and retain the HDMI audio warning. Coordinate the matching F1 correction with the interface change.

## Affected paths

docs/user-guide.md, Big Picture setup step 3.

## Constraints

Preserve runtime behavior, explicit confirmations and resume preferences. Do not claim a physical display test ran. This is a documentation correction, with no release or new feature announcement.

## Verification

Inspected ResumePage.save in src/button_buddy/gui/settings.py and display.cycle in src/button_buddy/display.py: apply defaults to False and returns after validating and printing the plan. Inspected Test resume actions separately for its saved-action execution and confirmations. python3 -B -m unittest discover -s tests -p test_documentation.py passed two tests. Active documentation search found no remaining claim that saving tests the display immediately. git diff --check passed.
