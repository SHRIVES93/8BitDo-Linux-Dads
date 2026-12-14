# Durable home recovery

## Problem

Home installation rollback kept its rename list only in memory. A killed process could leave a mixed installation with no automatic way to identify the originals. Service query failures looked like a deliberate disable, and invoking the CLI during activation could rewrite a saved login profile before the binary upgrade committed.

## Decision

Write a private, bounded version 1 recovery journal before moving files. Stage and flush replacements, preserve originals beside their destinations, and identify each file by inode and content. Replay rollback until activation commits; replay cleanup after that durable commit. Refuse unsupported journals, changed roots, unknown targets, unsafe control files, edited replacements and changed backups. Keep service recovery pending when the user manager is unavailable. Expose `install.sh --recover` without dependency or config prechecks, and automatically recover before another install or removal.

Read explicit stable service states and preserve enabled and running choices separately. Activate through systemctl without rewriting saved preferences. Preserve and validate optional release BUILD_COMMIT provenance. Document format-based upgrade/downgrade handling, future-schema preservation and the bounds of desktop removal recovery.

## Affected paths

- `packaging/home.py`: durable `Changes`, recovery entry point, private filesystem helpers, listener state validation, preference-neutral activation and optional BUILD_COMMIT staging.
- `install.sh`: recovery-only option.
- `tests/test_home_recovery.py`: isolated home lifecycle, actual process termination, fsync fault injection, service-state preservation and tamper/future-format cases.
- `tests/dependencies-smoke.sh`: explicit user-manager state in the existing disposable-container fixture.
- `docs/home-recovery.md`: automatic and explicit recovery, compatibility policy and limits.

## Constraints

Keep managed paths and existing settings bytes, preserve custom XDG locations, leave a deliberately disabled or inactive listener alone, and retain legacy untracked application backups. Fresh terminal setup still enables and starts the listener; graphical staging waits for approval. Never run as root. Unknown recovery formats and unrecognized files need review instead of destructive guessing.

The journal covers installation files and the resume listener. Existing login-repair removal and Plasma shortcut commands have external effects that are not an atomic part of rollback. Staging-only temporary directories may survive process death. Storage must honor fsync; these tests do not simulate physical storage failure or prove power-loss behavior on every filesystem.

## Verification

`python3 -B -m unittest discover -s tests` completed 519 tests: 479 passed and 40 skipped for unavailable GUI/environment capabilities. The 28 home-recovery tests all ran as a regular user. They include abrupt subprocess exits after journal creation, backup creation, staged app movement, individual file renames, service activation, repeat-interrupted rollback and committed cleanup; ENOSPC failures at journal and backup flushes; all four enabled/running combinations; an unavailable user manager; corrupted/oversized/future-version journals; changed roots, path traversal, edited files and symlinked backups; preserved future login profiles; and a real staged CLI rejecting unknown future config fields before replacement.

`bash -n install.sh uninstall.sh tests/dependencies-smoke.sh` and `git diff --check` passed. The full disposable dependency-container script was syntax checked only, not executed locally. Its user manager remains simulated. No booted desktop, Plasma D-Bus shortcut recovery, controller, suspend/resume, display, firmware or physical power-cut behavior was validated.
