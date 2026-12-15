# Pro 3 setup and recovery in the current guides

## Problem

The standard setup assumes that a controller watcher handles the first Guide tap and the user maps a repeat shortcut in Steam. The optional Pro 3 layout handles both actions itself and has a separate login service.

## Decision

Point to one receiver walkthrough from the setup and hardware guides. Explain which action enables the layout, when the saved connection allows offline removal, and how to undo the service before uninstalling. Check automatic resume separately from a manual Home + X request.

## Affected paths

- `docs/user-guide.md`, `docs/controllers.md`, `docs/controllers/pro3.md` and `docs/quick-setup.md`
- `docs/appimage.md`, `docs/getting-started/install.md` and the event map in `docs/architecture/README.md`

## Constraints

Keep USB wake independent of display refresh. The Pro 3 layout is experimental. Do not infer a physical controller model or a working wake path from its USB ID.

## Verification

Ran `python3 -B -m unittest tests.test_documentation tests.test_controller_guide tests.test_staging` (16 passed) and `python3 tools/hardware_docs.py check` (catalog matched). Compared the steps with Wizard, pro3.apply, pro3._action and quicksetup._controller. Actual controller input, wake, display and audio still need testing.
