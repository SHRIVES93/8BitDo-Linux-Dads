# Install or update Button Buddy ’95

Check the [changelog](../../CHANGELOG.md) for recent changes and the [release plan](../../docs/releases.md) for planned work.

Upgrading from 8BitDo Linux? Look for **Button Buddy ’95** in the applications menu. Use `button-buddy` for new commands. The `8bitdo-linux` package and original command still work. Existing settings and TV shortcuts keep working.

Replace VERSION with the number on your download. Choose the newest [GitHub prerelease](https://github.com/SHRIVES93/8BitDo-Linux-Dads/releases) or use the home installer below. Use one installation method per machine. For a package, download the matching file and use its actual path in place of the example.

| System | Install a downloaded package |
| --- | --- |
| CachyOS or Arch | `sudo pacman -U ./8bitdo-linux-VERSION-1-any.pkg.tar.zst` |
| Debian or Ubuntu | `sudo apt install ./8bitdo-linux_VERSION-1_all.deb` |
| Fedora | `sudo dnf install ./8bitdo-linux-VERSION-1*.noarch.rpm` |

Prefer a single file? The [Setup AppImage](../../docs/appimage.md) installs the host tools on x86-64 Linux. The [Flatpak guide](../../docs/flatpak.md) is an optional Wayland checklist that works alongside the host application.

Your package manager downloads required tools along with Button Buddy. Open **Dependencies** in the app to check extra tools for your desktop, including Plasma display controls. [See what gets installed](../../docs/dependencies.md).

Already using a system sleep hook to open Steam Big Picture? [Keep the hook](../../docs/display.md#keep-an-existing-big-picture-hook) and disable the helper's Steam action before enabling the service or running the home installer.

For the separate Steam resume listener, open **Button Buddy ’95 → Customize → Service → Enable at login** or run `8bitdo-linux enable` as your desktop user after package installation or upgrade. This restarts the listener with the installed version. Before removing a package, turn off [login repair](../customization/settings.md#repair-settings-at-login) with `button-buddy startup disable`, [stop the controller watcher](../../docs/reconnect.md#stop-and-remove-it), [remove its TV shortcut](../../docs/display.md#remove-the-shortcut), undo saved wake rules, run `8bitdo-linux disable`, then remove the package with your package manager. The [build guide](../../packaging/README.md) explains the package formats.

## Install from a checkout

Replace VERSION with the release number you downloaded. Run these commands as your regular user in a Linux desktop session with Bash, Git and a running systemd user manager. On CachyOS/Arch, Debian/Ubuntu and Fedora, the installer checks for missing tools up front and asks your package manager to download them together. Review the package list and authenticate when requested.

```sh
git clone --branch vVERSION https://github.com/SHRIVES93/8BitDo-Linux-Dads.git
cd 8BitDo-Linux-Dads
./install.sh
~/.local/bin/button-buddy status
```

Use `./install.sh --check` for a preview or `./install.sh --yes` to accept the package transaction automatically. Add `--with-steam` only if you want the installer to fetch Steam from Flathub when neither a native nor a Flatpak client is available. See [installation options and offline setup](../../docs/dependencies.md).

The installer starts a user service and enables it at login. To update, check out a newer release tag and run it again. Existing configuration is preserved. If `~/.local/bin` is outside your PATH, substitute `~/.local/bin/8bitdo-linux` for the command in the examples.

## Service and removal

```sh
8bitdo-linux status
journalctl --user -u resume-display.service -b
8bitdo-linux disable
8bitdo-linux enable
```

To remove a home installation, run `./uninstall.sh` in the checkout. It keeps your settings. See [home backups and recovery](../../docs/home-recovery.md) for the log, restore steps and handling edited files.
