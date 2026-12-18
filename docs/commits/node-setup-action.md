# Node setup action

## Problem

Both frontend workflows resolve Node versions on hosted runners. Requests
for the Node manifest can hit API rate limits.

## Decision

Pin actions/setup-node to v7.2.0 in both workflows for improved manifest
lookup and version selection.

## Affected paths

The browser and Decky build steps in `.github/workflows/browser.yml` and
`.github/workflows/decky.yml`.

## Constraints

Keep the Node 22 and 24 matrix, npm cache inputs and separate lockfiles. The
action runs on the hosted runner and leaves installed application
dependencies unchanged.

## Verification

Parsed each workflow with PyYAML and compared every job with main. Only the
setup-node revisions changed. Both lockfile paths exist and neither workflow
configures a registry. Linux packages and Setup AppImage passed on the
original proposal. Hosted matrix checks run again after rebase.
