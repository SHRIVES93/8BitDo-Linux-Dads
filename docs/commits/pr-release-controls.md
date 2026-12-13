# Document protected releases

## Problem

Local notes alone do not stop a pull request landing while package validation is still running.

## Decision

Explain the main branch rule, merge strategy and release checks for the native and portable artifacts.

## Affected paths

CONTRIBUTING.md and docs/publishing.md.

## Constraints

Maintain separate reviewed commits. A maintainer can merge once the checks pass without requiring a second account.

## Verification

Queried the active ruleset for main and confirmed a pull request and eight status checks are required. The guide links resolve.
