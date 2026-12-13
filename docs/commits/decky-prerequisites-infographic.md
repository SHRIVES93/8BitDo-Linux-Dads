# Decky prerequisites infographic

## Problem

The optional Decky prerequisite workflow needs the matching feature card
required by the repository's release-art guidance and player preference.

## Decision

Use the retained Button Buddy template to illustrate opening Dependencies,
reviewing Loader and plugin status, and following the guides before checking
again. Label the current source build 0.29.0 development and unreleased
source preview. Include the full text, alt text, source scope and exact
built-in image-generation prompt in a companion Markdown file.

## Affected paths

assets/releases/unreleased/decky-prerequisites.png and
assets/releases/unreleased/decky-prerequisites.md contain the card and
accessible text. docs/decky.md embeds the image and links its caption.

## Constraints

Preserve the master, recognizable penguin, palette and current tagline.
Do not claim a published package release or working Steam injection from
service/file checks. This feature card does not bump VERSION, publish an
announcement or backfill historical releases. A release overview and
version manifest belong to the eventual release work.

## Verification

Inspected the generated 1122 by 1402 RGB PNG for wording, source-preview
status, instructions, mascot consistency and readability. Its steps match
the implemented labels and its limitation distinguishes local detection
from Steam loading. The master remains unchanged. git diff --check passed.
