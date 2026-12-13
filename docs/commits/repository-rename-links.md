# Repository rename links

## Problem

The repository was renamed to `SHRIVES93/button-buddy-95`, but active download,
contribution and package links still used its former address. The source
installation instructions would also enter the wrong directory after cloning
from the new URL.

## Decision

Use the new canonical repository address throughout current documentation,
GitHub templates, package metadata and the Flatpak download link. Match the
installation guide's directory name to the new clone URL. Update the existing
release-caption test fixture to exercise the current address.

## Affected paths

- `README.md`, `CONTRIBUTING.md`, `.github` templates and active guides: download,
  issue, workflow, branch-rule and release-infographic links.
- `docs/getting-started/install.md`: clone URL and matching directory.
- `desktop` and `packaging`: homepage, bug tracker and host-helper download URLs.
- `plugins/decky/package.json` and `plugins/decky/plugin.json`: repository and
  social-image URLs. The lockfile has no repository URL to update.
- `tests/test_release_infographics.py`: current repository in a caption fixture.

## Constraints

Keep package names, application IDs, command aliases, install paths, services,
settings and artwork filenames stable. Leave historical notes unchanged. This
change follows the repository rename only; display-credit cleanup is separate.
There is no new feature, version or release announcement, so no new infographic
is required. Preserve all existing required build checks.

## Verification

- `git diff --check`: passed.
- `python3 -B -m unittest discover -s tests -p test_release_infographics.py`:
  all 29 tests passed.
- Parsed all three Decky JSON files and both affected AppStream XML files.
- Independent review confirmed the clone URL and directory match, the Decky
  lockfile remains consistent, and no active old repository slug remains.
- GitHub returned HTTP 301 from the former repository URL to the new address.
- GitHub's package and portable builds remain required before merge. No
  controller, display, service or settings behavior changed.
