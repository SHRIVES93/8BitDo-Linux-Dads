# Frontend dependency major policy

## Problem

Dependabot repeatedly proposes unsupported Decky compiler majors and Node
declarations beyond the documented build floor. Ordinary bot proposals lack
the mandatory commit note and cannot be merged without review.

## Decision

Keep weekly minor and patch proposals. Ignore major updates for @types/node
in both npm projects and for TypeScript in Decky until upstream support is
established. Keep browser compiler majors subject to the existing reviewed
dependency process. Document the supported floor and independent compiler pins.

## Affected paths

`.github/dependabot.yml`, `CONTRIBUTING.md`.

## Constraints

Do not waive the commit-context check, add automerge, freeze other updates,
alter production code, or suppress security advisories. Review deferred
majors when the support contract changes.

## Verification

Parsed Dependabot YAML and checked that both npm entries ignore Node typings
majors and only Decky ignores compiler majors. Existing schedules and
minor/patch grouping are unchanged. git diff --check passed; required
hosted CI remains unchanged. No new documentation links or artwork.
