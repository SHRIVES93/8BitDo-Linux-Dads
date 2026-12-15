# Reviewed release acceptance

Complete the [field checklist](../releases.md#field-validation) for a fixed
candidate, including two physical trials. A maintainer reviews the report
and records which features worked in each environment. Build checks verify
the software, while the report documents the physical results.

## Start a pending record

From a checkout with GitHub CLI authenticated, substitute the candidate’s
published tag for `vX.Y.Z`.

```sh
GITHUB_REPOSITORY=SHRIVES93/pudgypad \
  python3 tools/publish_channels.py acceptance --tag vX.Y.Z > candidate-acceptance.json
```

The command reads GitHub, verifies the candidate and writes a local draft
with `decision: pending`, empty scopes and no review details. Keep the
generated tag, commit and file digests unchanged.

Follow [schema.json](schema.json). Add one scope per tested environment,
up to 30 per record.

| Field | What to record |
| --- | --- |
| `environment` | Distro, desktop session, hardware, firmware if known, connection path, display, audio and installation method |
| `tested_artifacts` | Exact filenames used from the `assets` map, including the plugin if tested |
| `report_url` | HTTPS link to the report with build identity, tester, date, trials and redacted evidence |
| `outcomes` | All 11 results listed below |
| `accepted_features` | Only passing features approved for this setup. Use an empty list to retain a failed or unverified environment. |
| `limitations` | Failures, uncertainty, workarounds and untested combinations |

Set each of these outcomes to `pass`, `fail`, `uncertain` or `untested`.

- Installation and removal — `installation`, `upgrade`, `removal`
- Controller — `controller_connection`, `controller_wake`, `controller_input`
- Steam and TV — `big_picture`, `tv_refresh`, `picture`, `audio`, `decky`

## Promotion gate

Keep the decision pending until the release criteria are met. At least one
scope must include an accepted feature. Each accepted scope needs a passing
installation. Preserve failed wake results even when approving TV refresh.

After review, set `decision` to `accepted`. Include `reviewed_by`, an ISO 8601
`reviewed_at` with time zone and an HTTPS `review_url`. Submit
`docs/acceptance/vX.Y.Z.json` with the required change note in a documentation
PR. The maintainer can serve as reviewer.

The [publisher](../publishing.md#prepare-and-promote-a-stable-candidate)
reads the record from a fixed commit on `main`. Missing evidence, omitted
outcomes, mismatched files and approval of nonpassing features block channel
updates. The result links to the exact record and includes every tested
scope. Preserve the candidate tag and files throughout review.
