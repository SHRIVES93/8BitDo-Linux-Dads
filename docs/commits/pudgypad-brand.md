# PudgyPad brand

## Problem

The launcher, app, guides and plugin need a consistent product name that users can find after upgrading.

## Decision

Use PudgyPad across the interfaces, package descriptions and current guides. Match earlier managed launchers, reconnect units and Decky metadata during upgrades.

## Affected paths

Desktop and systemd templates, packaging, src/button_buddy, web source and bundle, plugins/decky, docs and associated tests.

## Constraints

Preserve the package and desktop IDs, service paths, settings and API. Keep historical release references and recognize only known generated files.

## Verification

Python discovery ran 801 tests with 61 skips and no failures. Browser build and 26 unit tests, Decky build and 22 tests plus 4 packaging tests passed. Chromium is absent locally. Physical hardware untested.
