# Release infographic template

## Problem

The release infographic existed only as a personal ChatGPT template. Repository
contributors and other assistants had no shared master or release instruction,
so new features could ship without a consistent visual explanation.

## Decision

Keep the original PNG as a versioned repository reference, with a reusable
manifest and copy template. Document the feature-card and release-overview
layouts, and make the infographic requirement discoverable through agent
instructions, contributing, publishing, the development index and PR checklist.
Require actual release status, verified controls, captions and alt text.

## Affected paths

- `assets/releases/templates/`: unchanged visual master, manifest example and
  copy/caption template.
- `docs/development/release-infographics.md`: authoring and publication standard.
- `AGENTS.md`, `CONTRIBUTING.md`, `docs/publishing.md`,
  `docs/development/README.md`, `.github/PULL_REQUEST_TEMPLATE.md`: workflow entry points.

## Constraints

Keep the existing mascot and tagline, and preserve the blank master unchanged.
Keep planned support separate from available functionality. Do not bump the
application version or backfill historical releases for a contributor workflow
change. Authoring asset links use GitHub URLs because nested template artwork
is not installed with the offline user guides. No application behavior changes.

## Verification

- `git diff --check`: passed.
- Pillow PNG verification: passed at 1122 × 1402 pixels.
- Byte comparison and SHA-256 confirmed the committed master is identical to
  the approved generated image (`b142ae9e1a389098d78ab99aa357d5bc8bbbae95f8b3e1e37a7725f7d3e96b74`).
- Parsed `manifest.example.json` successfully with Python's JSON parser.
- Reviewed the guide, examples and checklist for matching paths and schema.
- No hardware tests apply to these documentation and artwork changes.
