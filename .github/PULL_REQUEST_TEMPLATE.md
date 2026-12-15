## Why this change is needed

Describe the problem and who benefits.

## What changes

Describe what people can do and any limitations they should know about.

## Verification

List the checks actually run and any untested hardware.

- [ ] Atomic Conventional Commits include their completed change notes.
- [ ] If docs or behavior changed, I used the [documentation map](https://github.com/SHRIVES93/pudgypad/blob/main/docs/development/README.md#documentation-owners) to check the first-run steps, remove outdated directions and verify claims against this build.
- [ ] The commit range check passes and required build checks are green.

## Release and feature graphics

Follow the [infographic guide](https://github.com/SHRIVES93/pudgypad/blob/main/docs/development/release-infographics.md).

New graphics are only appropriate for relevant user-facing documentation or fully tested features already promoted to stable. Reuse accurate artwork; no graphics for ordinary changes, preview/nightly releases or version bumps.

- [ ] If adding artwork, verify controls, actual status, requirements, caption and alt text.
- [ ] If adding or updating a release manifest, validate committed assets with `python3 tools/release_infographics.py check origin/main..HEAD`.

Link any new artwork or mark this section not applicable. A missing release manifest is not a merge blocker.
