# Reviewed release acceptance

Stable publication requires a reviewed `vX.Y.Z.json` record in this directory.
It identifies the exact candidate commit and every published payload digest,
then preserves the human report's separate outcomes for each tested environment.
No candidate has been accepted merely by adding this mechanism.

Use the existing [field-validation criteria](../releases.md#field-validation)
and [candidate checklist](../release-acceptance-0.30.1.md), including the two
physical trials. A maintainer reviews those reports through the normal focused
documentation PR. This does not require a second maintainer account or create
a new approval service. Automated tests and signed build provenance establish
software identity, not physical results.

## Start a pending record

From an authenticated checkout, select the actual fixed prerelease tag:

```sh
GITHUB_REPOSITORY=SHRIVES93/button-buddy-95 \
  python3 tools/publish_channels.py acceptance --tag vX.Y.Z > candidate-acceptance.json
```

The command only reads GitHub. It verifies the downloaded release and emits
`decision: pending`, no reviewer, no review date and no tested scopes. The
generated artifact hashes must not be edited to accept different files.

Complete the record against [schema.json](schema.json). Each scope needs:

- `environment`: the actual distribution, desktop/session, controller/receiver,
  firmware when known, connection path, display/audio setup and installation route.
- `tested_artifacts`: filenames from the record's `assets` map that were actually
  used, including the matching plugin if tested.
- `report_url`: an HTTPS link to the human report with exact build identity,
  tester/date, previous installed version, trials and logs where available.
- `outcomes`: all of `installation`, `upgrade`, `removal`, `controller_connection`,
  `controller_wake`, `controller_input`, `big_picture`, `tv_refresh`, `picture`,
  `audio` and `decky`, each recorded as `pass`, `fail`, `uncertain` or `untested`.
- `accepted_features`: only the passing features actually approved for that
  environment. An empty list keeps an unsuccessful or unverified scope in the
  record. A scope with accepted features must have a passing installation.
- `limitations`: explicit failures, uncertainty, workarounds and untested
  configurations. Do not erase a failed wake result when accepting TV recovery.

After review, record `decision: accepted`, `reviewed_by`, a timezone-qualified
ISO 8601 `reviewed_at` and the HTTPS `review_url`. Commit the record as
`docs/acceptance/vX.Y.Z.json` in its documentation PR with the required change
note. The reviewer may also be the maintainer; the record documents the decision
and links its evidence. Leave it pending if the release criteria are not met.

## Promotion gate

The publisher reads the record from a fixed main commit after normal PR review,
even when that documentation commit is later than the candidate. It checks
the exact tag, source SHA and payload hashes, the review identity/link/time,
explicit scopes, and every separate outcome. Missing or pending evidence,
unreported outcomes or acceptance of failed/untested features blocks all
Latest/pointer writes. The result includes the immutable record URL and the
complete scopes, including failed and untested outcomes.

Human review remains responsible for the truth and adequacy of the linked
reports. The JSON validator cannot observe a controller, TV or physical resume,
and does not infer broad platform support from one accepted configuration.
Keep the candidate tag and files fixed; software changes require a new candidate.
