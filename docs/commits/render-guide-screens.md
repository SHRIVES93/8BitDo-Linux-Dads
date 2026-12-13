# Render guide screens

## Problem

The guide needs pictures of the installed interface without private machine information.

## Decision

Capture the real Tk windows in a virtual display with illustrative controller and service data on a separate preview branch.

## Affected paths

capture_guide.py and the guide-screens workflow.

## Constraints

Use a temporary config, no background worker and read-only repository access. Leave the capture harness out of distributed packages.

## Verification

Validated Python compilation and workflow YAML locally. The preview job renders five windows and exercises the new GUI tests under Xvfb. The first run exposed a test click before the list was visible. Wait for the window before clicking each row.
