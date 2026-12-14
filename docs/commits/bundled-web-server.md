# Bundled web server

## Problem

The new local browser service needs a maintained HTTP implementation without
introducing runtime downloads or a different server version on each distribution.
Home and Setup AppImage installations also need to work offline after download.

## Decision

Bundle the unmodified, platform-independent Waitress 3.0.2 wheel and its Zope
Public License 2.1. Pin its PyPI SHA-256 in requirements-web.txt and verify that
pin before importing the wheel. Refuse missing, changed or symlinked dependencies
instead of falling back to an unreviewed interpreter package. Provide a
maintainer-only update command that refreshes the requirement, wheel and license
together through pip's required-hash download mode.

## Affected paths

requirements-web.txt, vendor/python, src/button_buddy/web_dependency.py,
tools/update_web_dependency.py and tests/test_web_dependency.py.

## Constraints

Keep Python 3.9 compatibility. No runtime pip, installation network access,
bundled toolchain, global Python modification or automatic dependency updates.
The loader does not start a service or alter the current GUI default. Packaging
and service activation are separate follow-up changes. This does not establish
hardware or browser acceptance.

## Verification

python3 -B -m unittest tests.test_web_dependency -v passes both tests. They
import the actual bundled wheel through an isolated Python subprocess, verify
the copied license, and reject a missing, modified or symlinked wheel and an
unexpected requirement. The reviewed SHA-256 matches the published PyPI wheel.
The maintainer update command was run for the same version/hash and reproduced
the verified wheel and license; the tests passed again afterward.
