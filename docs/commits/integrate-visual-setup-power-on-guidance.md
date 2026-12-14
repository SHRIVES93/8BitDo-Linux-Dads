# Integrate visual setup with motherboard power-on guidance

## Problem

The motherboard and BIOS power-on assessment reached main while the visual
controller onboarding pull request was under review. The branches both
changed the desktop imports and user-guide introduction. The new power-on
GUI tests also assumed Home opened directly into the connection guide.

## Decision

Merge main into the reviewed onboarding branch without rewriting its five
atomic commits. Keep the modern controller home and the power-on assessment
in Home's wake step, Customize and Troubleshoot. Combine the development
guide introductions and preserve links for previously published previews.
Enter the connection guide explicitly in the power-on GUI fixture before
checking the same strict visibility and zoom assertions.

## Affected paths

- `src/button_buddy/gui/__init__.py`: retain the diagnostic assessment import
  alongside the modern desktop imports; remove the obsolete `PROJECT` import.
- `docs/user-guide.md`: describe both source features and preserve the tagged
  guides and release status link.
- `tests/test_power_on_gui.py`: open the redesigned setup flow and its wake
  step before testing power-on cards.
- Other files from main retain the reviewed motherboard assessment and tests.

## Constraints

Preserve controller photos, private labels, exact connection bindings and
dated manual Steam-player checks. Documented motherboard support must remain
separate from the current firmware configuration and receiver test outcome.
Do not weaken GUI wrapping, final-line visibility, repeated zoom or read-only
assertions. Preserve all reviewed commits and their context notes.

## Verification

- `/usr/bin/python3 -B -m unittest discover -s tests -v`: 559 tests discovered,
  501 executed successfully and 58 GUI tests skipped because this environment
  has no available X display.
- `git diff --check`: passed after resolving the two conflicts.
- Reviewed the shared wake controls, diagnostic display and capture pipeline;
  they retain the power-on assessment and explicitly enter the new setup flow.
- The required GitHub source job must execute all GUI tests under Xvfb and
  capture the combined interface before this updated branch is merged.
- No physical controller, motherboard shutdown wake, TV, audio or Steam player
  assignment was tested during conflict resolution.
