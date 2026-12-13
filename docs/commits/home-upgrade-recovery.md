# Recover the previous desktop installation after an interrupted upgrade

## Problem

The home installer replaced live files before activating the user service. A failed restart could leave an unusable mix of files. Removal also treated a substring in an unrelated launcher as proof of ownership.

## Decision

Stage and validate the command first. Save user settings privately, preserve existing service preferences and keep each original next to its destination until activation succeeds. Restore the originals on failure. Verify launcher contents, link targets and a digest of the installed tree before removal. Preserve older trees that have no digest. Record stage names only.

## Affected paths

- `install.sh` and `uninstall.sh` invoke `packaging/home.py` as the desktop user.
- `Changes` handles the reversible rename operations. `update` handles activation and restoration.
- `tests/test_home_recovery.py` exercises isolated homes and `docs/home-recovery.md` covers manual recovery.

## Constraints

Keep the existing command, new alias, service and settings paths. Leave personal refresh scripts and Steam layouts alone. System packages stay installed if home activation fails. A power cut can require manual recovery. Remove the managed shortcut through the regular Plasma command.

## Verification

Checked both shell scripts with `bash -n`. Ran `python3 -B -m unittest discover -s tests` in the isolated installer checkout. All nine new tests passed. Of 51 tests, 45 passed and six desktop tests skipped. The fixtures simulate the staged CLI, module installer and systemd manager. A real Linux desktop, controller, Plasma and HDMI equipment were unavailable for these tests.
