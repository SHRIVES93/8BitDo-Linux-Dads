# Stable and nightly channels

Choose **stable** for a deliberately approved release or **nightly** to try the latest published development snapshot. Both use the same application and settings. A channel describes how a build was selected; hardware compatibility still depends on the [recorded tests](hardware-notes.md) and [release criteria](releases.md).

A `0.x` version can be approved for stable under those criteria. This does not promise a final 1.0 API or certify every feature and platform. An optional experimental integration, such as the Decky companion, keeps its own validation status.

| Channel | Always-current Git tag | Fixed release tag | When it advances |
| --- | --- | --- | --- |
| Stable | `stable-latest` | `vX.Y.Z` | After a maintainer publishes an approved stable release |
| Nightly | `nightly-latest` | `nightly-YYYYMMDD-HHMMSS-COMMIT` | Daily, when a new main commit has passed every required build |

**Check the [release page](https://github.com/SHRIVES93/button-buddy-95/releases) for current channel availability.** The [0.30.1 acceptance checklist](release-acceptance-0.30.1.md) defines the evidence needed for that candidate; it remains a prerelease until its hands-on evidence and release review are accepted. `stable-latest` is created only after deliberate approval and never silently installs a preview instead. Until a stable release is available, use a published versioned preview or the nightly channel below. The original v0.30.0 preview retains its own tag and files.

## Copy and paste: nightly

Run this in a Linux desktop terminal as your regular user. You need Bash, Git and a running systemd user session. The command creates a fresh temporary checkout, prints the fixed release details and download URL, then runs the existing home installer. Review dependency prompts as usual.

```sh
bash -c 'set -e
bb_dir="$(mktemp -d)"
git clone --quiet --depth 1 --branch nightly-latest https://github.com/SHRIVES93/button-buddy-95.git "$bb_dir"
git -C "$bb_dir" for-each-ref --format="%(contents)" refs/tags/nightly-latest
bash "$bb_dir/install.sh"'
```

Run the same command again to update to the current nightly. The home installer preserves existing configuration and performs its normal upgrade checks. It does not reset a development checkout or automatically update the application in the background. See [home installation and recovery](home-recovery.md).

## Copy and paste: stable

**This command becomes available after the first stable release.** It uses the same installation path and will fail if `stable-latest` does not exist.

```sh
bash -c 'set -e
bb_dir="$(mktemp -d)"
git clone --quiet --depth 1 --branch stable-latest https://github.com/SHRIVES93/button-buddy-95.git "$bb_dir"
git -C "$bb_dir" for-each-ref --format="%(contents)" refs/tags/stable-latest
bash "$bb_dir/install.sh"'
```

Use one installation method per machine. If you installed a native package, follow the [removal procedure](getting-started/install.md#service-and-removal) before switching to the home installer. Moving from nightly to an older stable release is a downgrade: follow the [rollback guidance](releases.md#rolling-back), including its settings precautions.

## Fixed versions and downloads

The `*-latest` tags move. The `vX.Y.Z` and dated nightly tags stay fixed so a bug report, rollback or checksum always refers to the same code. To reproduce a specific build, replace `nightly-latest` in the command with its fixed tag.

Nightly release assets contain the source archive, x86-64 Setup AppImage, matching Decky ZIP, checksums and `channel.json`. The manifest records the exact source commit, host/plugin/API versions, build runs and immutable download URLs. The annotated latest tag identifies its corresponding release. Native `.deb`, RPM and Arch builds still run as CI checks, but nightly native packages and AUR recipes are not published: their existing numeric package versions do not distinguish successive nightly builds.

Stable and versioned preview releases retain their native package downloads. AUR recipes always pin a fixed source URL and checksum. GitHub's `/releases/latest` link selects a stable release; it does not select the newest nightly.

A candidate can become stable using the same fixed tag and identical files. Acceptance evidence and release notes can be recorded later without rebuilding the candidate. If packaged bytes need to change, publish a new version instead. See the [candidate promotion procedure](publishing.md#prepare-and-promote-a-stable-candidate).

The latest aliases are **Git tags**, not separate GitHub releases. A URL such as `/releases/download/nightly-latest/file.zip` is not a download endpoint. Use the immutable links from the selected nightly release or its `channel.json`; never combine a plugin from one nightly with a host from another.

## Optional Decky plugin

The terminal commands install the host only. Save the fixed release URL printed before installation, use its plugin ZIP, and follow the [Decky installation guide](decky.md). That URL comes from the locally cloned tag, so it still identifies the matching plugin if the remote latest tag advances during setup. Decky updates remain manual. A nightly's commit and release tag distinguish its build even when the numeric host or plugin version has not changed; those numeric versions alone do not identify a nightly.

## How publication works

The [Release channels workflow](https://github.com/SHRIVES93/button-buddy-95/actions/workflows/channels.yml) checks daily at **06:17 UTC**, and maintainers can run it manually. It reuses the successful Linux and AppImage artifacts for one exact main commit, verifies them, publishes a complete prerelease snapshot, and only then advances `nightly-latest`. Unchanged code does not need another nightly. Failed or incomplete builds leave the previous channel pointer in place.

Stable promotion is a deliberate maintainer release decision under the existing [field-validation requirements](releases.md#field-validation). A green nightly never promotes itself to stable. See [publishing and channel maintenance](publishing.md#maintain-release-channels) for the maintainer commands.
