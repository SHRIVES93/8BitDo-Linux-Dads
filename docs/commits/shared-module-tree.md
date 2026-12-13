# Stage modules from one source tree

## Problem

Both installers copied only top-level Python files. A nested desktop package would be absent after installation.

## Decision

Move the application to src/button_buddy. Use one package copier that descends into Python packages and excludes caches and symlinks.

## Affected paths

src/button_buddy, bin/8bitdo-linux, desktop/launcher.py, .gitignore, Makefile, packaging/install-python.sh, install.sh and tests.

## Constraints

Keep the command, service, asset paths and config format unchanged. Use Python 3.9 or newer.

## Verification

Unittest discovery found 43 tests, with 37 passes and six Linux skips locally. A fresh installation under a path containing spaces found every module and ran the CLI outside the checkout.
