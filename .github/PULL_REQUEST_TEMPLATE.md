## Why this change is needed

Describe the problem and who benefits.

## What changes

Describe the resulting behavior and any compatibility or migration details.

## Verification

List the checks actually run and any untested hardware.

- [ ] Atomic Conventional Commits include their completed change notes.
- [ ] The commit range check passes and required build checks are green.

## Release and feature graphics

Follow the [infographic guide](https://github.com/SHRIVES93/8BitDo-Linux-Dads/blob/main/docs/development/release-infographics.md).

- [ ] New available user-facing features have individual cards using the master template.
- [ ] A new release version includes its overview, feature list, PNGs, captions and alt text under `assets/releases/vX.Y.Z/`.
- [ ] The artwork matches the release's actual controls, status and requirements.
- [ ] `python3 tools/release_infographics.py check origin/main..HEAD` passes for the committed release assets.

Link the manifest and graphics, or explain why this change has no feature or release announcement. Internal/preparatory changes may be not applicable; a new release version still needs its overview.
