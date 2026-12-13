<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Publishing Button Buddy ’95

Use the [release plan](releases.md) for feature boundaries, rollback and field reports. The [build guide](../packaging/README.md) lists the tools for each distribution. The package identifier is `8bitdo-linux`. The repository URL and the existing systemd unit name remain compatible with the original project.

## Publish a preview

1. Make a focused commit with a three-part version in `VERSION`. Update the user guides and file a compatibility note for any newly observed hardware. Prepare the [release overview and feature infographics](development/release-infographics.md) from the checked-in template. Commit their PNGs, captions, alt text and manifest under `assets/releases/vX.Y.Z/`. Verify status, controls and requirements against the revision being released.
2. After committing the assets, run `python3 tools/release_infographics.py check origin/main..HEAD`. Open a pull request against main and review the commit checks, the portable builds and [Linux packages](https://github.com/SHRIVES93/8BitDo-Linux-Dads/actions/workflows/packages.yml). The required `check` job also validates the release's infographic manifest and files. The package workflow has read-only repository access. It builds the committed source once and uses that archive for all packages.
3. Download the `linux-release` artifact for that commit and compare the SHA-256 manifest with its contents. Check package contents, dependencies and the executable file modes. Use a real desktop to record the [field validation](releases.md#field-validation) results separately.
4. After the pull request merges, confirm the tested commit is on main. Download the two portable artifacts from the same revision and check each SHA-256 sidecar. Tag the build commit as `vX.Y.Z` and publish the archive, packages, source RPM, AUR metadata and `SHA256SUMS` in a GitHub prerelease. Record unresolved issues, supported installation formats and hardware evidence. Include the AppImage and the Flatpak guide with their individual checksum files. Compare all published asset digests to the files you tested. A checksum detects corruption. It does not replace a maintainer signature.
5. Include the overview and new-feature cards in the release notes, with their plain-text captions, alt text and clickable guide links. Use image URLs pinned to the release tag so later artwork cannot silently change an earlier announcement. A preview release must say **Available in preview**; keep planned functionality out of the available-feature list.

Never replace the source archive underneath a published PKGBUILD. Ship an updated version if any bytes change.

## Distribution channels

| Channel | Path to users |
| --- | --- |
| CachyOS and Arch | Install the package archive with pacman. Maintainers can submit the generated PKGBUILD and .SRCINFO through the [AUR process](../packaging/README.md#prepare-an-aur-submission). |
| Debian and Ubuntu | Install the local .deb with apt. A maintained archive or Ubuntu PPA needs separate source packaging and repository signing. |
| Fedora | Use the local noarch RPM. The source RPM can also serve as input to a [COPR](https://copr.fedorainfracloud.org/) project. |
| openSUSE and other systemd desktops | Use the home installer. Adapt RPM dependencies and macros in an [OBS](https://openbuildservice.org/) project before advertising a native build. |
| AppImage | The [x86-64 Setup AppImage](appimage.md) carries the home installer and launches a persistent host installation. |
| Flatpak | The [Wayland guide](flatpak.md) copies commands. The native helper owns the actual USB, Bluetooth and desktop actions. |
| Snap | A sandboxed distribution would need an integration design for host services. No Snap is currently produced. |

Store listings and stable hardware compatibility are separate milestones from building these packages.
