# Stable and nightly channels

Check [available downloads](https://github.com/SHRIVES93/pudgypad/releases)
before choosing a channel. Both commands install PudgyPad for your Linux
account. Use one installation method per machine. The terminal installer
starts the resume listener. Check for a [Steam sleep hook](display.md#keep-an-existing-big-picture-hook)
first so that only one service requests Big Picture.

| Choose | What you get | Git tag |
| --- | --- | --- |
| Nightly | A development snapshot from `main` after required builds pass | `nightly-latest` |
| Stable | A fixed release approved after [hands-on testing](releases.md#field-validation) | `stable-latest` |

The stable command works once the first release is approved. If a channel
has no tag yet, its command stops. Check the [hardware reports](hardware-notes.md)
for results on a particular setup.

## Copy and paste nightly

Run this in a Linux desktop terminal as your regular user. You need Bash,
Git and a running systemd user session. The command downloads a temporary
checkout, prints the fixed release details and starts the home installer.
Review the dependency prompts before installing.

```sh
bash -c 'set -e
bb_dir="$(mktemp -d)"
git clone --quiet --depth 1 --branch nightly-latest https://github.com/SHRIVES93/pudgypad.git "$bb_dir"
git -C "$bb_dir" for-each-ref --format="%(contents)" refs/tags/nightly-latest
bash "$bb_dir/install.sh"'
```

## Copy and paste stable

Use the same desktop terminal and account requirements as nightly.

```sh
bash -c 'set -e
bb_dir="$(mktemp -d)"
git clone --quiet --depth 1 --branch stable-latest https://github.com/SHRIVES93/pudgypad.git "$bb_dir"
git -C "$bb_dir" for-each-ref --format="%(contents)" refs/tags/stable-latest
bash "$bb_dir/install.sh"'
```

Updates are manual. Run the command for your channel again to update the
[home installation](home-recovery.md). The installer preserves your settings.

## Fixed versions and downloads

Save the fixed tag and commit printed during installation for bug reports
and [rollback](releases.md#rolling-back). To install a specific build,
replace both occurrences of the channel tag in the command with its fixed
tag. The moving tags have no download files of their own.

- **Nightly** tags use `nightly-YYYYMMDD-HHMMSS-COMMIT`. Downloads include the source archive, x86-64 Setup AppImage, matching Decky ZIP and checksums. Use `channel.json` for exact versions, commit, build runs and download URLs.
- **Versioned releases** use `vX.Y.Z` and can include [distribution packages](getting-started/install.md). GitHub’s [Latest link](https://github.com/SHRIVES93/pudgypad/releases/latest) selects a stable release.

## Optional Decky plugin

The commands install the host only. Use the Decky ZIP from the fixed release
URL printed by the command. Two nightlies can show the same version number
and contain different code. [Install and update Decky manually](decky.md).

## How publication works

The [channel workflow](https://github.com/SHRIVES93/pudgypad/actions/workflows/channels.yml)
checks daily for a new build. A failed or incomplete build leaves the channel
unchanged. Stable requires a maintainer’s approval. See [channel maintenance](publishing.md#maintain-release-channels)
for verification details and manual runs.
