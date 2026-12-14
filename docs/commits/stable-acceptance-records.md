# Stable acceptance records

## Problem

Stable synchronization checked release classification and exact CI bytes but did
not enforce the existing requirement for reviewed physical evidence. A maintainer
could accidentally advance Latest and stable-latest with no recorded decision.

## Decision

Require a later reviewed-main acceptance JSON record bound to the fixed candidate
commit and every payload digest. Validate explicit environments, report/review
links, separate outcomes and accepted features before any publication writes.
Preserve failed and untested scopes. Provide a read-only pending-record generator,
an editor schema and maintainer guidance; create no actual acceptance record.

## Affected paths

tools/publish_channels.py, tests/test_release_channels.py, docs/acceptance/,
docs/publishing.md, Makefile's installed acceptance guide/schema and this note.

## Constraints

The existing human field-validation criteria still determine acceptance. JSON
and CI cannot prove physical observations, no second reviewer is required, and
this change neither publishes nor reclassifies any release. Later evidence must
not retag or rebuild tested software. All artifact programs remain unexecuted.

## Verification

python3 -B -m unittest discover -s tests -p test_release_channels.py -v:
25 tests passed, including rejection of missing/pending/wrong-build evidence,
failed or untested accepted features, incomplete outcomes and duplicate JSON
fields; later-main evidence preserves wake failure and untested Decky. Existing
nightly, exact-CI-byte, no-write and actual gh HTTP download tests still pass.
The native staging regression test also passes with the new guide and schema
installed alongside the other active documentation.
