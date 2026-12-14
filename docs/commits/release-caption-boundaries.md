# Release caption boundaries

## Problem

The channel publisher ends the public caption at an Image alt text heading.
The new release captions used an inline label, which would include their
production briefs in future nightly announcements.

## Decision

Use the existing Image alt text heading in all three v0.31.0 captions. Keep
the public feature text before it and retain accessibility/production details
after it without changing the images or publisher behavior.

## Affected paths

assets/releases/v0.31.0/release.md, guided-usb-wake.md and tv-mode.md.

## Constraints

Preserve release status, feature claims, image bytes, captions and alt text.
This corrects the format expected by the existing channel publisher; it does
not introduce a feature or change software behavior.

## Verification

Rendered all three cards with publish_channels.artwork and confirmed the
public output includes each feature while excluding production briefs and
the duplicate alt-text section. git diff --check passed. Re-run the normal
commit-context and release-infographic range checks after committing.
