# Current controller instructions

## Problem

Hardware and troubleshooting pages sent readers through different controls for the same tasks.

## Decision

Use the browser labels and the installed pudgypad command. Separate PC wake, TV refresh and Steam input so a report identifies which action actually worked.

## Affected paths

- `.github/ISSUE_TEMPLATE/controller-report.md`
- `docs/configurations.md`
- `docs/controllers.md`
- `docs/controllers/README.md`
- `docs/customization/README.md`
- `docs/customization/settings.md`
- `docs/diagnostics.md`
- `docs/display.md`
- `docs/hardware-notes.md`
- `docs/power-on.md`
- `docs/power/README.md`
- `docs/reconnect.md`
- `docs/troubleshooting/README.md`
- `docs/usb.md`
- `docs/wake-on-lan.md`
- `docs/wake.md`

## Constraints

Keep exact builds and USB IDs in field evidence. Preserve firmware limits, safety checks and rollback commands.

## Verification

`python3 -B -m unittest discover -s tests -p test_documentation.py` passed all 3 tests. `python3 -B tools/hardware_docs.py check` matched the generated table to the catalog. No hardware tests were run.
