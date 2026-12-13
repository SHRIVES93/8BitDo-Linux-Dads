# Correct the AppStream developer identifier

## Problem

The Linux validator rejected the uppercase developer ID and stopped bundle creation.

## Decision

Use the lowercase reverse domain for the developer. Preserve the application ID and launchable file.

## Affected paths

The guide metainfo XML and tests/test_flatpak.py.

## Constraints

Retain full AppStream validation in the Linux job.

## Verification

Reproduced developer-id-invalid in GitHub job 150976133968. Both local metadata tests passed with the new ID. Linux validation remains a release gate.
