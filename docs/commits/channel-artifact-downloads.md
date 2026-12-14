# Channel artifact downloads

## Problem

The first nightly workflow, run 49198503705 at main commit
cc8eb0dd419361531b6792a309afa33548f2b777, stopped while downloading the
linux-release artifact. The log reported a failed download and exit code 1;
the adapter discarded the CLI diagnostic, so the actual HTTP status was not
recorded. The shared downloader sent application/octet-stream for both
release assets and Actions artifacts. GitHub documents JSON negotiation for
the Actions archive redirect, while release assets need octet-stream to
select binary content. The failed attempt ended before a release or channel
pointer was created; the correction addresses that API contract discrepancy.

## Decision

Use application/vnd.github+json for Actions artifact downloads and retain
application/octet-stream for release asset downloads. Include bounded CLI
errors with HTTP status when available; redact token values, credential
headers and URLs before reporting them. Exercise the actual installed gh
process against a local HTTP server that enforces the different media types
and redirects to binary ZIP bytes. Keep this transport regression separate
from the existing fake GitHub publication tests.

The endpoint contracts are documented in
[Actions artifacts](https://docs.github.com/en/rest/actions/artifacts#download-an-artifact)
and [release assets](https://docs.github.com/en/rest/releases/assets#get-a-release-asset).

## Affected paths

tools/publish_channels.py selects the download media type and sanitizes CLI
diagnostics. tests/test_release_channels.py covers real CLI requests,
redirected binary output, error status and diagnostic redaction. This note
records the observed failure, limited correction and verification.

## Constraints

Keep artifact and release digest verification, exact source/API pairing,
successful build requirements, draft publication ordering and channel
pointer protections unchanged. Never print publishing tokens or signed
download URLs. The tests use loopback HTTP and dummy credentials; they skip
only the transport cases when gh is unavailable to a local contributor.
CI has gh and runs them. This is an internal distribution fix with no
application feature, VERSION change or new artwork announcement.

## Verification

All 23 release-channel tests passed locally with the installed gh CLI,
including the three local HTTP transport cases. They confirm JSON
negotiation followed by raw binary download for Actions, octet-stream
negotiation for release assets, and a bounded HTTP 403 diagnostic without
the fixture tokens or signed URL. The other 20 publication boundary tests
continue to pass. git diff --check passed. Required PR and exact-main build
checks must pass before retrying publication; this local verification did
not access external credentials, publish a release or install any package.
