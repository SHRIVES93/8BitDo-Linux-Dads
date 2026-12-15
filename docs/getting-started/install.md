# Install or update PudgyPad

Check the [changelog](../../CHANGELOG.md) for recent changes and the [roadmap](../roadmap.md) for planned work.

Package availability describes an installation path. For personal hardware results, adjacent distro starting points and the limits of automated checks, see [tested hardware](../hardware-notes.md) and [configurations](../configurations.md). Choose the path for your desktop before configuring TV actions.

The [current browser user guide](../user-guide.md) covers this **development checkout**. For the native interface shipped in the **v0.32.0 preview**, use its [tagged guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.32.0/docs/user-guide.md). Its [release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.32.0) records the exact preview build and publication status.

For an older installation, use its tagged guide: [v0.31.1](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.1/docs/user-guide.md), [v0.31.0](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.0/docs/user-guide.md), [v0.30.1](https://github.com/SHRIVES93/button-buddy-95/blob/v0.30.1/docs/user-guide.md), [v0.30.0](https://github.com/SHRIVES93/button-buddy-95/blob/v0.30.0/docs/user-guide.md) or [v0.29.0](https://github.com/SHRIVES93/button-buddy-95/blob/v0.29.0/docs/user-guide.md). The earlier v0.30.1 candidate retains its [own acceptance checklist](../release-acceptance-0.30.1.md). **F1** opens help for your installed build.

The optional experimental [Decky plugin 0.1.0](../decky.md) pairs with host **0.32.0** from the same fixed release. It requires host API 1, introduced in host 0.30.0; v0.29.0 lacks that interface. Installing the plugin ZIP does not install the host application. Keep the host and plugin from the same release when testing a candidate. The setup wizard is in the desktop application.

Upgrading from 8BitDo Linux? Look for **PudgyPad** in the applications menu. Run `pudgypad status` on a new build. The `button-buddy` command still works and is used below for compatibility with older releases. The `8bitdo-linux` package and original command still work. Existing settings and TV shortcuts keep working.

In the current development source, that shortcut opens the local browser app.
It uses your default desktop browser, serves only this computer, and starts its
normal-user background service when needed. Closing the tab lets accepted
operations finish; reopen the shortcut to return. The interface and server are
included in the installation and work without Node.js, pip or an online account.
The older native interface remains available as `button-buddy gui --native`
with the optional `native-gui` dependencies while physical acceptance of the
browser migration is pending. Tagged releases retain their own documented UI.

For a copy/paste command without a version number, choose a [stable or nightly channel](../release-channels.md). Nightly uses the home installer from `nightly-latest`; `stable-latest` is available only after a stable release is approved. The channel command installs the host, and the optional Decky ZIP must come from the same fixed release. For candidate validation, install its fixed version instead of a moving channel.

For native packages, choose a fixed `vX.Y.Z` release from the [downloads](https://github.com/SHRIVES93/button-buddy-95/releases) and replace VERSION with its number. Nightly builds use the home installer or Setup AppImage. Use one installation method per machine. Download the matching package file and use its actual path in place of the example.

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
git clone --branch vVERSION https://github.com/SHRIVES93/button-buddy-95.git
cd button-buddy-95
./install.sh
~/.local/bin/button-buddy status
```

Use `./install.sh --check` for a preview or `./install.sh --yes` to accept the package transaction automatically. Add `--with-steam` only if you want the installer to fetch Steam from Flathub when neither a native nor a Flatpak client is available. See [installation options and offline setup](../../docs/dependencies.md).

The installer starts the resume listener and enables it at login. The browser
service starts on demand when you open the app. To update, check out a newer
release tag and run the installer again. It preserves existing configuration
and refuses to replace a browser app while an operation is active or queued.
Let that operation finish, then retry. If `~/.local/bin` is outside your PATH,
use `~/.local/bin/button-buddy` in the examples.

## Service and removal

```sh
button-buddy status
journalctl --user -u resume-display.service -b
```

Before removing a native package:

1. Let current app operations finish, then run `button-buddy web-stop` in your desktop terminal. The command refuses to cancel active or queued work. Run it before a native package upgrade as well, then reopen the app afterward.
2. Turn off [login repair](../customization/settings.md#repair-settings-at-login) with `button-buddy startup disable`.
3. [Turn off controller refresh](../reconnect.md#stop-and-remove-it), [remove the managed TV shortcut](../display.md#remove-the-shortcut) and [undo saved USB wake rules](../wake.md#remove-a-plan).
4. Run `button-buddy disable`, then remove the `8bitdo-linux` package through your package manager.

To remove a home installation, run `./uninstall.sh` in the checkout. It keeps your settings. See [home backups and recovery](../home-recovery.md) for the log, restore steps and handling edited files. Undo any saved system wake rules separately before removing the tools.

For browser startup problems, check `journalctl --user -u button-buddy-web.service -b`
and your desktop's default HTTP browser. If a build or session changed while work
was running, let it finish and reopen the shortcut to start the installed version.
