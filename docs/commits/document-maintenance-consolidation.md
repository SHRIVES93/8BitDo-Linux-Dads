# Document maintenance consolidation

## Problem

The Unreleased summary described the Decky addition but not the consolidated setup, navigation and maintenance boundaries. Its earlier wording also placed Decky before the host source gate and could imply physical TV recovery had been confirmed.

## Decision

Summarize the implemented source-preview consolidation: one automatic setup, grouped controls and checks, canonical guides and generated hardware summaries, retirement of the copy-only Flatpak checklist, shared service inspection and saved-intent handling. Describe the parallel Decky/host builds and required bundle accurately. State that TV refresh needs action confirmation and manual resume tests execute the reviewed settings snapshot even if another interface changes saved preferences.

## Affected paths

CHANGELOG.md, Unreleased section, and this context note. The implementation and its focused verification remain in their separate commits.

## Constraints

Keep published release entries and VERSION unchanged. These source changes do not modify the released v0.29.0 packages or announce a release. Preserve native and Flatpak Steam support, the physical-validation limitation and the existing release-artwork policy. No runtime or hardware changes occur in this summary commit.

## Verification

The integration baseline completed 284 tests before the final follow-ups: 264 passed and 20 display-dependent tests skipped. The follow-up commits retain their focused device-result and reviewed-resume-snapshot verification in their notes. After integrating those commits, python3 -B -m unittest discover -s tests -p test_documentation.py passed two tests, python3 tools/hardware_docs.py check passed, and git diff --check passed. Full candidate GUI and packaging validation remains with integration CI; no physical controller, Steam or HDMI result is claimed.
