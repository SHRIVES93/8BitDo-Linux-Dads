<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Publishing Button Buddy ’95

Use the [release plan](releases.md) for feature boundaries, rollback and field reports. The [build guide](../packaging/README.md) lists the tools for each distribution. The package identifier is `8bitdo-linux`. The repository URL and the existing systemd unit name remain compatible with the original project.

## Publish a preview

1. Make a focused commit with a three-part version in `VERSION`. Update the user guides and file a compatibility note for any newly observed hardware. Do not generate release artwork for a preview or prepare speculative stable artwork.
2. Open a pull request against main and review the commit checks, Setup AppImage and [Linux packages](https://github.com/SHRIVES93/button-buddy-95/actions/workflows/packages.yml), including the Decky build. The required `check` job validates any committed infographic manifests and files; a version change without artwork is valid. The package build jobs have read-only repository access. They build the committed source once and use that archive for all native packages. After successful main-push builds, isolated jobs attest the tested Linux bundle and AppImage without executing the downloaded application code.
3. Download the `linux-release` artifact for that commit and compare the SHA-256 manifest with its contents. Check package contents, dependencies and the executable file modes. Use a real desktop to record the [field validation](releases.md#field-validation) results separately.
4. After the pull request merges, confirm the tested commit is on main. Download the Setup AppImage artifact from the same revision and check its SHA-256 sidecar. Tag the build commit as `vX.Y.Z` and publish the archive, packages, source RPM, AUR metadata, Decky ZIP and `SHA256SUMS` in a GitHub prerelease. Record unresolved issues, supported installation formats and hardware evidence. Include the AppImage with its checksum file. Compare all published asset digests to the files you tested. A checksum detects corruption. It does not replace a maintainer signature.
5. Use text release notes with clickable guide links. Make preview status and unverified or experimental functionality clear. Existing historical release artwork may remain published; do not generate new preview graphics.

Never replace the source archive underneath a published PKGBUILD. Ship an updated version if any bytes change.

## Prepare and promote a stable candidate

A stable candidate uses the preview publication steps above and remains a prerelease while acceptance is pending. A `0.x` version may be selected for stable after the [release criteria](releases.md#field-validation) are met; changing the GitHub classification does not make an experimental feature or an untested platform validated. The [0.30.1 checklist](release-acceptance-0.30.1.md) records the intended reference setup, exact candidate and evidence still needed.

Do not prepare new candidate or staged stable artwork. The previously
committed v0.30.1 images are historical assets; retain them without making
them promotion prerequisites.

Test the published candidate, then record the exact tag, full commit, tested package and results in the human field report. Add the report and a [structured acceptance record](acceptance/README.md) through a focused documentation PR and link them from the release notes. The publisher requires `docs/acceptance/vX.Y.Z.json` on reviewed main to identify the exact files, reviewer, evidence and accepted feature/environment scopes. Failed, uncertain and untested outcomes remain in that record. This later evidence commit does not move the candidate tag or require rebuilding its files. Complete the existing release checks and resolve the acceptance decision before promotion.

Once accepted, edit only the existing release's title, notes and prerelease classification. Preserve the source archive, packages, AppImage, plugin ZIP, checksums and tag. The stable-channel workflow verifies those payloads against retained CI artifacts, or verified exact-build attestations when those artifacts have expired, before updating GitHub's Latest selection and `stable-latest`. If any packaged bytes must change, prepare a new version and validate that candidate instead.

After successful stable synchronization, create a consolidated infographic
only if this release introduces fully tested user-facing features. Follow
the [infographic guide](development/release-infographics.md), commit artwork
separately through a documentation PR and pin the release-note image to
that merged documentation commit. Do not retag, rebuild or replace tested
software assets. A stable fix-only or maintenance release does not require
new artwork.

## Maintain release channels

The [channel guide](release-channels.md) owns user-facing installation commands and channel selection. Fixed `vX.Y.Z` releases and `nightly-YYYYMMDD-HHMMSS-COMMIT` snapshots retain their original tags and assets. The only moving tags are `stable-latest` and `nightly-latest`; they are annotated discovery pointers, with no separate release assets attached to them.

The **Release channels** workflow runs daily at 06:17 UTC and supports manual dispatch. Its publication job has `contents: write`, `actions: read` and `attestations: read`; package and AppImage build jobs remain read-only. Separate main-push signing jobs have only read access to repository contents plus the OIDC and attestation write permissions needed to sign already-tested bytes. It runs trusted publisher code from main, never pull-request code with a publishing token. One concurrency group serializes channel updates and queues pending requests so a nightly cannot replace a waiting stable refresh.

For a nightly, the publisher selects main once and requires successful **push** runs of both `packages.yml` and `portable.yml` for that exact SHA. It verifies artifact archive digests, internal checksums, the source commit and host/plugin/API pairing. It copies the source, AppImage and plugin from those successful builds into a draft, adds checksums and `channel.json`, and verifies uploaded digests before publication. The prerelease is explicitly excluded from GitHub's stable Latest selection. Only a complete published snapshot may advance `nightly-latest`; unchanged code is skipped, and an older run cannot move the channel backward. If a build is incomplete or unsuccessful, fix or finish that build and run the channel workflow again.

Nightlies use concise text notes describing the exact source commit, build
identity and pending physical validation. They do not generate, require or
embed release infographics. The nightly and stable publishers validate
software payloads independently of artwork; any committed infographic
manifests are still checked by the commit-context job.

Nightly native packages and AUR metadata are deliberately excluded: the current numeric version and package revision would otherwise assign different code the same package identity. Continue testing those formats. Implement and verify distinct package-version ordering before adding them as nightly downloads. Never change a versioned release's archive or point an AUR source URL at a moving channel alias.

To refresh nightly manually from an authenticated maintainer checkout:

```sh
gh workflow run channels.yml --ref main -f channel=nightly
```

Stable remains a human release decision. Complete the [field validation](releases.md#field-validation), versioned release checks and notes, and publish or promote the selected `vX.Y.Z` release as **non-prerelease** using the [candidate procedure](#prepare-and-promote-a-stable-candidate). The release event verifies the payloads against the matching CI artifacts, marks that approved release as GitHub's Latest, and refreshes `stable-latest`. It does not rebuild the candidate, change a preview's classification, or bypass those release requirements. For releases that predate this workflow, or to retry the pointer update, specify an already-published stable tag:

```sh
gh workflow run channels.yml --ref main -f channel=stable -f release_tag=v1.0.0
```

The stable publisher refuses drafts, prereleases, incomplete assets, missing or pending acceptance, commits outside main and backward pointer movement. Retained CI artifacts are compared byte for byte. When an artifact is missing or expired, every published payload must instead have a valid GitHub/Sigstore build-provenance attestation bound to this repository, the exact source and signer commit, `refs/heads/main`, the expected packages/AppImage workflow and a GitHub-hosted runner. An integrity error in an available CI download never selects this fallback. Older unsigned candidates still fail closed after CI evidence expires; there is no checksum-only exception or rebuilding of published bytes. Successful exact-commit push runs and reviewed hardware acceptance remain required in both paths. A stable release published by another workflow using `GITHUB_TOKEN` does not trigger a second release workflow; invoke this synchronization explicitly in that case.

Do not create `stable-latest` merely to make a download command succeed. Until a stable candidate is approved, leave that channel unavailable. A failure after creating a draft leaves the previous latest pointer intact; inspect the workflow log and retry instead of replacing an existing published snapshot.

## Distribution channels

| Channel | Path to users |
| --- | --- |
| CachyOS and Arch | Install the package archive with pacman. Maintainers can submit the generated PKGBUILD and .SRCINFO through the [AUR process](../packaging/README.md#prepare-an-aur-submission). |
| Debian and Ubuntu | Install the local .deb with apt. A maintained archive or Ubuntu PPA needs separate source packaging and repository signing. |
| Fedora | Use the local noarch RPM. The source RPM can also serve as input to a [COPR](https://copr.fedorainfracloud.org/) project. |
| openSUSE and other systemd desktops | Use the home installer. Adapt RPM dependencies and macros in an [OBS](https://openbuildservice.org/) project before advertising a native build. |
| AppImage | The [x86-64 Setup AppImage](appimage.md) carries the home installer and launches a persistent host installation. |
| Snap | A sandboxed distribution would need an integration design for host services. No Snap is currently produced. |

The separate [Flatpak checklist is retired](flatpak.md). Flatpak Steam remains supported by the host app. Store listings and stable hardware compatibility are separate milestones from building these packages.

## Verify durable build provenance

New main-push builds publish signed provenance to GitHub's attestation registry,
separately from expiring Actions artifact archives. Checksums still detect
corruption; attestations additionally identify the trusted build workflow and
source commit. They do not certify hardware results or replace package repository
signing for an eventual APT/RPM repository.

With a current GitHub CLI supporting the documented attestation verification
flags, a maintainer can inspect a downloaded payload with:

```sh
gh attestation verify ./8bitdo-linux-X.Y.Z.tar.gz \
  --repo SHRIVES93/button-buddy-95 \
  --signer-workflow SHRIVES93/button-buddy-95/.github/workflows/packages.yml \
  --source-digest FULL_CANDIDATE_COMMIT --signer-digest FULL_CANDIDATE_COMMIT \
  --source-ref refs/heads/main --deny-self-hosted-runners
```

Use `portable.yml` for an AppImage. The stable publisher enforces these same
constraints on every payload if retained CI bytes are unavailable. Missing
attestations, unavailable verification services, unsupported CLI versions or
failed verification leave the channel pointer unchanged. Keep the published
fixed tag and assets; do not replace a candidate to manufacture fresh evidence.
See the [GitHub verification command](https://cli.github.com/manual/gh_attestation_verify)
and the [upstream attestation action](https://github.com/actions/attest).
