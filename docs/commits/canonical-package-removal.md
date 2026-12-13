# Canonical package removal

## Problem

The packaging guide repeated removal instructions that omitted login repair and bypassed its saved intent with a direct systemctl command. The publishing guide also said all artifacts used the native source archive even though Decky builds separately from the same checkout revision.

## Decision

Keep the home-to-native migration warning, but delegate package removal to the canonical installation guide so its login-repair-first order stays authoritative. Use the public button-buddy command for activation and scope source-archive reuse to native packages.

## Affected paths

packaging/README.md and docs/publishing.md.

## Constraints

Preserve package IDs, service ownership, Steam Flatpak support and the existing build/release gates. No runtime behavior, artifact layout or release status changes. This documentation correction needs no feature announcement or new release artwork.

## Verification

python3 -B -m unittest discover -s tests -p test_documentation.py passed two tests. Confirmed the linked Service and removal section disables login repair first. git diff --check passed. No package installation, service changes or physical tests were performed.
