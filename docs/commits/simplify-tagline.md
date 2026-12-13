# Simplify tagline

## Problem

The README tagline includes a production credit that the project owner asked to remove.

## Decision

Remove the production sentence so the tagline reads only “Less tinkering. More gaming.”

## Affected paths

`README.md` contains the public tagline. This note records the reason for the wording change.

## Constraints

Preserve the existing tagline wording and bold formatting. Keep the rest of the README and application behavior unchanged.

## Verification

Reviewed the one-line README diff and ran `git diff --check` successfully. Application tests are not needed for this wording change; the existing required pull-request checks still gate merging.
