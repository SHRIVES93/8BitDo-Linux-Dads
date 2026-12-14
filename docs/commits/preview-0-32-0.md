# Preview 0 32 0

## Problem

The guided setup changes cannot replace files in the published v0.31.1
maintenance preview. A new fixed version must identify the changed host while
keeping the optional Decky plugin and host API pairing explicit.

## Decision

Prepare host 0.32.0 as a feature preview with plugin 0.1.0 and API 1 unchanged.
Update current download, setup and pairing references, document the new
single-device flow and observations, and preserve earlier release references
and acceptance scope. Use text release notes and require all PR and exact-main
builds before publication. This version does not claim physical acceptance or
promote a stable channel.

## Affected paths

VERSION, CHANGELOG.md and README.md identify the preview. docs/user-guide.md,
docs/getting-started/install.md and docs/decky.md point to matching versioned
host/plugin instructions. docs/releases.md records the new validation scope
while retaining the earlier maintenance preview and stable candidate context.

## Constraints

Published tags and assets remain unchanged. Preserve host API 1, plugin 0.1.0,
package identifiers and install formats. Stable acceptance requires real
evidence against this exact build. Test answers inside the wizard are private
session observations and do not replace field reports. No new preview artwork
or official marketplace submission is part of this version preparation.

## Verification

python3 -B -m unittest tests.test_documentation tests.test_staging
tests.test_release_infographics tests.test_release_channels -q passed all
55 tests for this version preparation. git diff --check passed. The
versioned PR must pass its commit-context, source/real-Tk, Decky, native-package,
checksum-bundle and Setup AppImage jobs before merging. Release files must
come from passing builds for the exact merge revision and be checked against
their checksums, embedded source commit, package contents and published asset
digests. Hardware wake, TV/audio recovery and administrator prompts remain
unverified on physical hardware for this new build.
