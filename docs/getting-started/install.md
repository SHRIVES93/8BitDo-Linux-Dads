# Install or update PudgyPad

## Choose your guide

Press **F1** for help in the app. The development build and the published preview can both display **0.32.0**. If PudgyPad opens in your browser, use the browser guide.

- **Development source** — [Browser app](../user-guide.md). The local service starts on demand and lets submitted actions finish after the tab closes. The app includes its server and needs no Node.js, pip or online account.
- **[v0.32.0 preview](https://github.com/SHRIVES93/pudgypad/releases/tag/v0.32.0)** — [Native app](https://github.com/SHRIVES93/pudgypad/blob/v0.32.0/docs/user-guide.md).
- **Earlier releases** — [v0.31.1](https://github.com/SHRIVES93/pudgypad/blob/v0.31.1/docs/user-guide.md), [v0.31.0](https://github.com/SHRIVES93/pudgypad/blob/v0.31.0/docs/user-guide.md), [v0.30.1](https://github.com/SHRIVES93/pudgypad/blob/v0.30.1/docs/user-guide.md), [v0.30.0](https://github.com/SHRIVES93/pudgypad/blob/v0.30.0/docs/user-guide.md) or [v0.29.0](https://github.com/SHRIVES93/pudgypad/blob/v0.29.0/docs/user-guide.md).

For release testing, use a fixed build and its matching files. The [v0.30.1 checklist](../release-acceptance-0.30.1.md) applies only to that candidate. For routine updates, see [stable and nightly channels](../release-channels.md).

The optional [Decky plugin](../decky.md) needs the desktop host. Pair experimental plugin 0.1.0 with host 0.32.0 from the same release. Host API 1 first shipped in 0.30.0, so 0.29.0 cannot run the plugin.

## Install a package

Check [tested hardware](../hardware-notes.md) and [your desktop’s setup options](../configurations.md) before enabling TV features. See the [changelog](../../CHANGELOG.md) for completed work and [roadmap](../roadmap.md) for future plans.

After installing the development build, look for **PudgyPad** in the applications menu or run `pudgypad status`. The examples use `button-buddy` for compatibility with earlier releases. The `8bitdo-linux` package, original command, saved settings and TV shortcuts still work.

For native packages, choose a fixed `vX.Y.Z` release from the [downloads](https://github.com/SHRIVES93/pudgypad/releases) and replace VERSION with its number. Nightly builds use the home installer or Setup AppImage. Use one installation method per machine. Download the matching package file and use its actual path in place of the example.

| System | Install a downloaded package |
| --- | --- |
| CachyOS or Arch | `sudo pacman -U ./8bitdo-linux-VERSION-1-any.pkg.tar.zst` |
| Debian or Ubuntu | `sudo apt install ./8bitdo-linux_VERSION-1_all.deb` |
| Fedora | `sudo dnf install ./8bitdo-linux-VERSION-1*.noarch.rpm` |

Prefer a single file? The [Setup AppImage](../appimage.md) installs the host tools on x86-64 Linux. Already installed the former Flatpak checklist? See [migration to the desktop app](../flatpak.md). Steam installed through Flatpak remains a supported Steam client.

Your package manager downloads required tools along with PudgyPad. Follow the setup guide for your installed version. For extra tools such as Plasma display controls, the development browser app uses **Help & recovery → Check the tools this PC needs → Check selected tools**. The **v0.32.0 native interface** uses **Troubleshoot → System checks**. [See what gets installed](../dependencies.md).

Already using a system sleep hook to open Steam Big Picture? [Keep the hook](../../docs/display.md#keep-an-existing-big-picture-hook) and disable the helper's Steam action before enabling the service or running the home installer.

If PudgyPad should run actions when Linux wakes, open **Settings → Background helpers & recovery** in the development browser app and choose **Enable helper** under **Resume helper**. The **v0.32.0 native interface** uses **Customize → After resume → Run actions after resume**. The terminal command `button-buddy enable` starts the listener with the installed version and enables it at login. Review the [saved resume preferences](../customization/settings.md#resume-actions) before enabling it. The [build guide](../../packaging/README.md) explains package formats.

## Install from a checkout

Replace VERSION with the release number you downloaded. Run these commands as your regular user in a Linux desktop session with Bash, Git and a running systemd user manager. On CachyOS/Arch, Debian/Ubuntu and Fedora, the installer checks for missing tools up front and asks your package manager to download them together. Review the package list and authenticate when requested.

```sh
git clone --branch vVERSION https://github.com/SHRIVES93/pudgypad.git
cd pudgypad
./install.sh
~/.local/bin/button-buddy status
```

Use `./install.sh --check` for a preview or `./install.sh --yes` to accept the package transaction automatically. Add `--with-steam` only if you want the installer to fetch Steam from Flathub when neither a native nor a Flatpak client is available. See [installation options and offline setup](../../docs/dependencies.md).

The installer starts the resume listener and enables it at login. To update,
check out a newer release tag and run the installer again. It preserves
your configuration. On browser builds, let any active or queued operations
finish before retrying a blocked update. If `~/.local/bin` is outside your PATH,
use `~/.local/bin/button-buddy` in the examples.

## Service and removal

```sh
button-buddy status
journalctl --user -u resume-display.service -b
```

**Native packages with the browser app** — Before upgrading or removing the package, let pending work finish and run `button-buddy web-stop` in your desktop terminal. It refuses to cancel active or queued work. Reopen the app after an upgrade. Skip this command for the published v0.32.0 native preview and earlier releases.

To remove a native package, follow these steps.

1. Turn off [login repair](../customization/settings.md#repair-settings-at-login) with `button-buddy startup disable`.
2. [Turn off controller refresh](../reconnect.md#stop-and-remove-it), [remove the managed TV shortcut](../display.md#remove-the-shortcut) and [undo saved USB wake rules](../wake.md#remove-a-plan).
3. Run `button-buddy disable`, then remove the `8bitdo-linux` package through your package manager.

To remove a home installation, run `./uninstall.sh` in the checkout. It keeps your settings. See [home backups and recovery](../home-recovery.md) for the log, restore steps and handling edited files. Undo any saved system wake rules separately before removing the tools.

For browser startup problems, check `journalctl --user -u button-buddy-web.service -b`
and your desktop's default HTTP browser. If a build or session changed while work
was running, let it finish and reopen the shortcut to start the installed version.
