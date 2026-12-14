<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Publishing Button Buddy ’95

Use the [release plan](releases.md) for feature boundaries, rollback and field reports. The [build guide](../packaging/README.md) lists the tools for each distribution. The package identifier is `8bitdo-linux`. The repository URL and the existing systemd unit name remain compatible with the original project.

## Publish a preview

1. Make a focused commit with a three-part version in `VERSION`. Update the user guides and file a compatibility note for any newly observed hardware. Prepare the [release overview and feature infographics](development/release-infographics.md) from the checked-in template. Commit their PNGs, captions, alt text and manifest under `assets/releases/vX.Y.Z/`. Verify status, controls and requirements against the revision being released.
2. After committing the assets, run `python3 tools/release_infographics.py check origin/main..HEAD`. Open a pull request against main and review the commit checks, Setup AppImage and [Linux packages](https://github.com/SHRIVES93/button-buddy-95/actions/workflows/packages.yml), including the Decky build. The required `check` job also validates the release's infographic manifest and files. The package workflow has read-only repository access. It builds the committed source once and uses that archive for all native packages.
3. Download the `linux-release` artifact for that commit and compare the SHA-256 manifest with its contents. Check package contents, dependencies and the executable file modes. Use a real desktop to record the [field validation](releases.md#field-validation) results separately.
4. After the pull request merges, confirm the tested commit is on main. Download the Setup AppImage artifact from the same revision and check its SHA-256 sidecar. Tag the build commit as `vX.Y.Z` and publish the archive, packages, source RPM, AUR metadata, Decky ZIP and `SHA256SUMS` in a GitHub prerelease. Record unresolved issues, supported installation formats and hardware evidence. Include the AppImage with its checksum file. Compare all published asset digests to the files you tested. A checksum detects corruption. It does not replace a maintainer signature.
5. Include the overview and new-feature cards in the release notes, with their plain-text captions, alt text and clickable guide links. Use image URLs pinned to the release tag so later artwork cannot silently change an earlier announcement. A preview release must say **Available in preview**; keep planned functionality out of the available-feature list.

Never replace the source archive underneath a published PKGBUILD. Ship an updated version if any bytes change.

## Prepare and promote a stable candidate

A stable candidate uses the preview publication steps above and remains a prerelease while acceptance is pending. A `0.x` version may be selected for stable after the [release criteria](releases.md#field-validation) are met; changing the GitHub classification does not make an experimental feature or an untested platform validated. The [0.30.1 checklist](release-acceptance-0.30.1.md) records the intended reference setup, exact candidate and evidence still needed.

For 0.30.1, prepare both announcement states before tagging:

- Keep `assets/releases/v0.30.1/release.png` and `release.md` as the candidate overview and caption. Its normal manifest has that single overview and an empty `new_features` list because this release preparation adds no application feature.
- Commit `stable-release.png` and `stable-release.md` in the same directory as a staged alternative for an accepted release. Keep its caption and alt text with it, and make its staged purpose clear. It is not the current announcement and is not a second overview in the active manifest.
- Review both PNGs, captions and alt text before the candidate is tagged. The manifest check covers the active candidate overview; reviewers also check that the staged pair is present, readable and accurate. The stable alternative must retain the experimental Decky status and unverified-platform limits without inventing test outcomes.
- Publish the prerelease notes with only the candidate overview. All image and guide URLs remain pinned to the fixed `v0.30.1` tag.

Test the published candidate, then record the exact tag, full commit, tested package and results in the human field report. Add the report and acceptance decision through a focused documentation PR and link them from the release notes. This later evidence commit does not move the candidate tag or require rebuilding its files. Complete the existing release checks and resolve the acceptance decision before promotion.

Once accepted, edit only the existing release's title, notes and prerelease classification. Switch its announcement to the already reviewed `stable-release.png` and caption at the same fixed tag. Preserve the source archive, packages, AppImage, plugin ZIP, checksums and tag. The stable-channel workflow then verifies those payloads against the retained CI artifacts before updating GitHub's Latest selection and `stable-latest`. If any packaged bytes must change, prepare a new version and validate that candidate instead.

## Maintain release channels

The [channel guide](release-channels.md) owns user-facing installation commands and channel selection. Fixed `vX.Y.Z` releases and `nightly-YYYYMMDD-HHMMSS-COMMIT` snapshots retain their original tags and assets. The only moving tags are `stable-latest` and `nightly-latest`; they are annotated discovery pointers, with no separate release assets attached to them.

The **Release channels** workflow runs daily at 06:17 UTC and supports manual dispatch. Its publication job has `contents: write` and `actions: read`; existing package and AppImage build jobs remain read-only. It runs trusted publisher code from main, never pull-request code with a publishing token. One concurrency group serializes channel updates and queues pending requests so a nightly cannot replace a waiting stable refresh.

For a nightly, the publisher selects main once and requires successful **push** runs of both `packages.yml` and `portable.yml` for that exact SHA. It verifies artifact archive digests, internal checksums, the source commit and host/plugin/API pairing. It copies the source, AppImage and plugin from those successful builds into a draft, adds checksums and `channel.json`, and verifies uploaded digests before publication. The prerelease is explicitly excluded from GitHub's stable Latest selection. Only a complete published snapshot may advance `nightly-latest`; unchanged code is skipped, and an older run cannot move the channel backward. If a build is incomplete or unsuccessful, fix or finish that build and run the channel workflow again.

Nightlies include the current version's reviewed release overview and feature cards, pinned to the dated snapshot tag. They announce an automated build with pending physical validation, without inventing new feature or hardware claims. Release-channel infrastructure changes do not introduce a new application feature or change the host's numeric version. Keep the normal infographic requirements for new application features and versioned release announcements.

Nightly native packages and AUR metadata are deliberately excluded: the current numeric version and package revision would otherwise assign different code the same package identity. Continue testing those formats. Implement and verify distinct package-version ordering before adding them as nightly downloads. Never change a versioned release's archive or point an AUR source URL at a moving channel alias.

To refresh nightly manually from an authenticated maintainer checkout:

```sh
gh workflow run channels.yml --ref main -f channel=nightly
```

Stable remains a human release decision. Complete the [field validation](releases.md#field-validation), versioned release checks, notes and artwork, and publish or promote the selected `vX.Y.Z` release as **non-prerelease** using the [candidate procedure](#prepare-and-promote-a-stable-candidate). The release event verifies the payloads against the matching CI artifacts, marks that approved release as GitHub's Latest, and refreshes `stable-latest`. It does not rebuild the candidate, change a preview's classification, or bypass those release requirements. For releases that predate this workflow, or to retry the pointer update, specify an already-published stable tag:

```sh
gh workflow run channels.yml --ref main -f channel=stable -f release_tag=v1.0.0
```

The stable publisher refuses drafts, prereleases, incomplete assets, commits outside main and backward pointer movement. Complete the first synchronization while the exact CI artifacts are retained; expired or mismatched artifacts block synchronization rather than causing a rebuild or replacement of published bytes. A stable release published by another workflow using `GITHUB_TOKEN` does not trigger a second release workflow; invoke this synchronization explicitly in that case.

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
