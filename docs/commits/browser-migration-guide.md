# Browser migration guide

## Problem

Readers need to distinguish the current local-browser implementation from the
unchanged v0.32.0 release files, understand that the browser uses the same Python
hardware core, and find one owner for transport and recovery documentation.

## Decision

Describe the development browser default, local/offline use, background action
lifetime, TV sizing and optional native fallback. Update the architecture and
documentation map for browser/operation ownership and summarize the change in
Unreleased notes without claiming a new stable release or hardware acceptance.

## Affected paths

- `README.md`: current-source browser behavior and existing-release distinction.
- `CHANGELOG.md`: user-visible migration and reliability changes.
- `docs/architecture/README.md`, `docs/development/README.md`: ownership and
  links to canonical contracts and validation.

## Constraints

Preserve the tested-hardware scope, existing service/configuration names, exact
release tags and stable acceptance gate. Reuse existing accurate artwork; no
new infographic is justified by a development migration.

## Verification

- Documentation link suite passed during the integrated 764-case host run.
- Reviewed names against the browser guide and implemented CLI defaults.
- The full browser and package workflows still gate merge; physical hardware
  observations and stable promotion remain separate exact-build work.
