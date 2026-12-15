# Pudgy badges

## Problem

Readers need to distinguish personal testing, community evidence and known limitations for a specific feature and setup.

## Decision

Publish a five-status table with named badges, individual portraits and a Hardware Lab illustration. Link the key from the guide index and provide reusable art.

## Affected paths

docs/pudgy-approved.md, docs/README.md, assets/guides/README.md and the eleven new PNG files under assets/guides.

## Constraints

Keep personal approval exclusive to hands-on testing by the maintainer. Preserve prior evidence and leave hardware classifications unchanged.

## Verification

Checked relative links, heading anchors, all eleven image sizes and transparency. Inspected the five badges at table width. Both test_staging.py tests passed. No physical tests performed.
