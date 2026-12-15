<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Publishing PudgyPad

Publish a fixed candidate for testing. Promote the same files once the
[release checklist](releases.md#field-validation) is complete. The
[build guide](../packaging/README.md) covers the `8bitdo-linux` packages.

## Publish a preview

1. Set a three-part version in `VERSION`, check the guides and document any verified hardware results. Open a PR against `main`. Check commit context, [Linux packages](https://github.com/SHRIVES93/pudgypad/actions/workflows/packages.yml), browser, Decky and Setup AppImage jobs.
2. After merge, pick one `main` commit with successful push builds. Download its `linux-release` and `setup-appimage` artifacts. Verify `SHA256SUMS` and the AppImage and Decky checksum files. Check package contents, dependencies and executable modes.
3. Tag that commit `vX.Y.Z` and publish a GitHub prerelease with the source archive, distribution packages, source RPM, AUR metadata, Setup AppImage, Decky ZIP and all checksum files. Compare the published digests with the files you tested.
4. Write text release notes with links to the guides, supported installation methods and hardware evidence. Identify experimental features and unresolved issues. Keep previews and nightlies free of new release artwork.

Never replace a published archive or change a fixed tag. A change to the
downloaded files requires a new version and another round of testing.

## Prepare and promote a stable candidate

1. Keep the release marked as a prerelease while running the [field checklist](releases.md#field-validation). Record the exact files, results and limitations in the human report.
2. Submit the [acceptance record](acceptance/README.md) in a focused documentation PR. It must be reviewed and merged to `main`. Link the report and the record in the release notes.
3. Once approved, update only the release title, notes and prerelease classification. Keep the tag and downloads fixed. The [channel workflow](#maintain-release-channels) verifies the files and acceptance before it marks the release as GitHub’s Latest and updates `stable-latest`.

Only consider new artwork after stable synchronization for fully tested,
user-facing features. Follow the [infographic guide](development/release-infographics.md).
Reuse accurate artwork first. For a new overview, submit a separate
documentation PR and pin its release-note link to the merged commit. Maintenance releases need no new artwork. The commit
check validates any committed manifests and assets independently of promotion.

## Maintain release channels

[Installation commands](release-channels.md) use two moving Git tags,
`nightly-latest` and `stable-latest`. Each annotated tag identifies a fixed
release and its URL. Keep releases, source URLs and AUR checksums pinned to
fixed tags.

The [Release channels workflow](https://github.com/SHRIVES93/pudgypad/actions/workflows/channels.yml)
runs trusted code from `main` with `contents: write`, `actions: read` and
`attestations: read`. One queue serializes updates. The build jobs have
read-only repository access. Separate signing jobs on pushes to `main`
use OIDC and attestation write access to sign the tested files without
running the downloaded application.

Both channels require successful `main` push runs of `packages.yml` and
`portable.yml` for the exact commit. The publisher checks artifact digests,
internal checksums, source identity and matching host, plugin and API versions.
It rejects backward movement of the channel tags.

### Nightly

The workflow checks daily at 06:17 UTC. To run it manually, use an
authenticated maintainer checkout.

```sh
gh workflow run channels.yml --ref main -f channel=nightly
```

The publisher selects `main` once, verifies the build and uploads the source,
AppImage, plugin, checksums and `channel.json` to a draft. It compares the
uploaded digests, publishes a prerelease excluded from GitHub’s Latest
selection and only then advances `nightly-latest`. A retry verifies a
published snapshot or completes a matching draft. Check the workflow log
before retrying a failed run.

Keep testing distribution packages and AUR metadata in CI. Their numeric
versions can identify multiple nightly builds. Publish them only with fixed
versioned releases until distinct nightly version ordering is available.

### Stable

Publishing a full release triggers synchronization. To retry or synchronize
a release created with `GITHUB_TOKEN`, replace `vX.Y.Z` with the approved
tag and dispatch the workflow explicitly.

```sh
gh workflow run channels.yml --ref main -f channel=stable -f release_tag=vX.Y.Z
```

Drafts, prereleases, incomplete downloads, commits outside `main` and
missing or pending acceptance block synchronization. The publisher compares
the release files with the retained CI artifacts. Only missing or expired
artifacts permit the [attestation check](#verify-durable-build-provenance).
An integrity failure stops publication. Keep the channel unavailable until
a candidate passes every check.

## Distribution channels

| Channel | Path to users |
| --- | --- |
| CachyOS and Arch | Install with pacman. Maintainers can submit the generated PKGBUILD and .SRCINFO through the [AUR process](../packaging/README.md#prepare-an-aur-submission). |
| Debian and Ubuntu | Install the local .deb with apt. An archive or Ubuntu PPA needs source packaging and repository signing. |
| Fedora | Install the noarch RPM. The source RPM can also serve as input to a [COPR](https://copr.fedorainfracloud.org/) project. |
| openSUSE and other systemd desktops | Use the home installer. Test RPM dependencies and macros in [OBS](https://openbuildservice.org/) before offering a distribution package. |
| AppImage | The [x86-64 Setup AppImage](appimage.md) runs the home installer and launches PudgyPad. |
| Snap | A sandboxed package would need a design for host services. No Snap is available. |

## Verify durable build provenance

GitHub stores signed build attestations separately from expiring Actions
artifacts. If CI artifacts expire, every release payload needs a valid
attestation from this repository, the matching workflow and a GitHub-hosted
runner. Both the source and signer commits must match the candidate on
`refs/heads/main`.

To inspect a source archive, substitute its version and the full commit
in this command. Use `portable.yml` for the AppImage.

```sh
gh attestation verify ./8bitdo-linux-X.Y.Z.tar.gz \
  --repo SHRIVES93/pudgypad \
  --signer-workflow SHRIVES93/pudgypad/.github/workflows/packages.yml \
  --source-digest FULL_CANDIDATE_COMMIT --signer-digest FULL_CANDIDATE_COMMIT \
  --source-ref refs/heads/main --deny-self-hosted-runners \
  --predicate-type https://slsa.dev/provenance/v1
```

Missing attestations, unavailable verification services, unsupported CLI
versions or failed verification stop synchronization. Checksums alone cannot
establish build provenance. Keep hardware review and package repository
signing separate. See the [GitHub verification command](https://cli.github.com/manual/gh_attestation_verify)
and [attestation action](https://github.com/actions/attest).
