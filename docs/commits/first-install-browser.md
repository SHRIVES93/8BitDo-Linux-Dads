# First install browser

## Problem

Readers had to identify a build before trying a controller.

## Decision

Start with a checkout that matches the guide. Point setup and recovery to the same browser flow so someone can test a controller before enabling optional actions.

## Affected paths

- `CHANGELOG.md`
- `README.md`
- `docs/README.md`
- `docs/appimage.md`
- `docs/dependencies.md`
- `docs/getting-started/README.md`
- `docs/getting-started/install.md`
- `docs/home-recovery.md`
- `docs/quick-setup.md`
- `docs/setup.md`
- `docs/user-guide.md`

## Constraints

Keep real package and service names, the installer checks and the steps to undo each change. Leave the prelaunch timeline in Git.

## Verification

`python3 -B -m unittest discover -s tests -p test_documentation.py` passed all 3 tests. No hardware tests were run.
