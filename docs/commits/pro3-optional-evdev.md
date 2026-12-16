# Optional Pro 3 input dependency

## Problem

The virtual controller needs Python evdev. Most users will never enable this feature.

## Decision

Expose a separate pro3 prerequisite group in the existing reviewed package installer. Check that the required Python classes import successfully before offering a package.

## Affected paths

The bin/dependencies checker, dependencies.py help and browser_api.py group list share the new name. docs/dependencies.md and tests/test_deps_script.py cover the distribution packages.

## Constraints

Leave the automatic groups unchanged. Package readiness cannot establish access to input nodes or a working controller.

## Verification

Bash syntax passed and all 17 dependency script tests passed with simulated package managers, including stale approvals and a second installation attempt. No real packages were installed.
