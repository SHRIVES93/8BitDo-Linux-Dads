# Installed build identity

## Problem

The source tar identifies its commit in Git PAX metadata, but installation drops
that archive metadata. Same-version nightlies cannot identify their exact source
from VERSION alone, making build-specific human verification hard to preserve.

## Decision

Generate BUILD_COMMIT from the exact commit archived by the source/AppImage
builders and stage it beside VERSION in native installations. Keep it out of
Git and leave older markerless archives explicitly unknown. Reject a source
archive whose marker disagrees with its Git commit identity during publication.
The home installer preserves/validates this optional file in its recovery change.

## Affected paths

packaging/build.sh, packaging/appimage/build.sh, Makefile, .gitignore,
tools/publish_channels.py, source/archive publication tests and packaging/README.md.

## Constraints

No version, tag or published artifact changes. The marker is identity metadata,
not proof of a trusted build or physical test. Source export remains committed
bytes plus a deterministic generated file; no uncommitted product files enter it.
Native staging accepts historical archives with no marker.

## Verification

The source-archive test builds a private committed fixture twice and checks
identical bytes, marker contents, matching PAX SHA, regular-file type and the
commit timestamp rather than current filesystem time. Thirty-one publisher
tests pass including rejection of a conflicting marker and acceptance of legacy
markerless fixtures. Both edited build scripts pass bash syntax checks.
