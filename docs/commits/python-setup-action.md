# Python setup action

## Problem

The host test job depends on the runner installer to provide the declared
Python floor and current stable series. Failures selecting an interpreter
need useful diagnostics.

## Decision

Pin actions/setup-python to v7.1.0, which updates installer dependencies and
error reporting. Continue to select the interpreter through the matrix.

## Affected paths

The python job in `.github/workflows/packages.yml`.

## Constraints

Preserve Python 3.9 and 3.15, the desktop test libraries, and the package
bundle gate. This job uses only the python-version input and does not rely
on pip-install.

## Verification

Parsed the workflow with PyYAML and verified that only the setup-python
revision changed. Both Python versions remain in the matrix. Linux packages
and Setup AppImage passed on the original proposal. The hosted checks will
exercise both versions again.
