# Public decky preview

## Problem

The Decky companion and host command interface are on main, but the latest public v0.29.0 packages predate that interface. Players currently have to locate matching workflow artifacts, and active guides describe the new navigation and optional Decky checks as source-only. Publishing the plugin with the old host would produce an incompatible installation.

## Decision

Prepare host 0.30.0 and the first public Decky plugin 0.1.0 as a GitHub preview. Point the player guides at exact tagged downloads, state the required pairing, and retain the manual ZIP installation path. Publish the release overview and one master-template card for each new feature: the Decky companion and optional local Decky checks. Describe simpler navigation as consolidation of existing controls. Use the existing required build gates and release artifacts without adding an automatic publishing workflow.

## Affected paths

`VERSION` and `CHANGELOG.md` identify the new preview. `docs/decky.md`, `docs/getting-started/install.md`, `docs/user-guide.md`, `docs/dependencies.md`, `docs/diagnostics.md`, `docs/releases.md` and `packaging/README.md` describe the release availability and host/plugin pairing. `assets/releases/v0.30.0/` contains the release manifest, three PNGs and their briefs, captions and alt text.

## Constraints

Keep the plugin optional, unprivileged and dependent on the installed local host API. Do not overwrite v0.29.0 artifacts or change its historical hardware evidence. Keep plugin version 0.1.0 because it has never been published. No official Decky Store or Armada Store submission is part of this release. The initial Decky validation target remains CachyOS, Plasma Wayland and native Steam Big Picture; physical trials, Steam Deck Gaming Mode and Armada support remain unverified. Preserve required PR checks and merge-commit history. Retain the project's AI disclosure.

## Verification

Local verification passed 4 Decky packaging tests, 11 frontend tests, TypeScript checking and Rollup, 53 Decky detection/bridge/integration tests, 24 host API tests, and 2 documentation tests. The built plugin passed ZIP layout, metadata, integrity and checksum verification; two consecutive packaging runs produced identical bytes. All three new cards were visually reviewed, and their PNG integrity was checked. The exact committed release candidate must also pass the existing commit-context, infographic, full host/GUI, native package, Decky and Setup AppImage CI gates before merge and publication. Physical hardware and live Steam/Decky testing are not available in this environment.
