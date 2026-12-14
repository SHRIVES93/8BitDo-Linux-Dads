# Versioned browser guide links

## Problem

The installation page described the current browser guide as the v0.32.0
native guide and used native-only control labels without their version scope.
The 0.32.0 and 0.31.1 release descriptions also linked to the changing current
guide instead of the controls shipped in those fixed previews.

## Decision

Identify the current guide as development browser documentation and link the
v0.32.0 native guide at its tag. Name the implemented browser prerequisite and
resume-helper controls while identifying the corresponding v0.32.0 native
paths. Pin the three guide links in the 0.32.0 and 0.31.1 release descriptions
to their matching tags and existing section anchors.

## Affected paths

docs/getting-started/install.md and docs/releases.md.

## Constraints

Preserve release versions, preview classifications, published files and
historical acceptance scope. Keep this a documentation correction without
application changes, new artwork or a wider guide rewrite.

## Verification

python3 -B -m unittest tests.test_documentation -v passes both local document
and image-link checks. Five distinct tagged guide/file anchor targets in the
edited pages were checked against the local v0.32.0 and v0.31.1 Git tags;
First setup and Reading from the couch exist at those versions. Reviewed
the browser labels in web/src/App.tsx and web/src/pages.tsx, and the native
labels in the tagged v0.32.0 guide. git diff --check passes. No HTTP link
availability or application/runtime test is claimed for this docs-only change.
