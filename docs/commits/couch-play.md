# Couch play

## Problem

After setup, players still had to leave the app to try Steam and suspend.

## Decision

Add a deliberate launcher and separate wake review and suspend controls. Keep automatic resume preferences unchanged.

## Affected paths

Home, Steam, CLI play command, setup plan, guide, changelog, version and tests.

## Constraints

Use the selected Steam client. Keep suspend behind a default-no confirmation. Never change USB policy automatically.

## Verification

All 19 quick setup and four Steam tests passed. The suspend test mocked the system command. Real hardware remains unverified.
