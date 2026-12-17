# Install PudgyPad

Use the [source checkout](#install-from-a-checkout) to try the app described in this guide. You need a Linux desktop with a systemd user session, a default browser, Bash and Git. Run the installer as your regular desktop user.

Choose one installation method per PC. If Steam already opens Big Picture through a sleep hook, [check that hook](../display.md#keep-an-existing-big-picture-hook) before enabling resume actions.

## Install from a checkout

Open a terminal on your gaming PC.

```sh
git clone https://github.com/SHRIVES93/pudgypad.git
cd pudgypad
./install.sh
~/.local/bin/pudgypad status
```

On CachyOS, Arch, Debian, Ubuntu and Fedora, the installer checks for missing tools and asks before installing packages. It starts the resume listener and enables it at login. To inspect the plan first, use `./install.sh --check`. See [dependencies](../dependencies.md) for offline installation, optional Steam and other choices.

Open **PudgyPad** from the applications menu. You should see **Set up a controller** in your browser. [Try your first game](../user-guide.md#first-setup).

If your shell can’t find `pudgypad`, use `~/.local/bin/pudgypad`. For a guided install from a single file, see [Setup AppImage for x86-64 Linux](../appimage.md).

## Install a package

If you have a distribution package built from this source, install it with your package manager. Replace the example filename with the file you downloaded. The package name is `8bitdo-linux`.

| System | Install command |
| --- | --- |
| CachyOS or Arch | `sudo pacman -U ./8bitdo-linux-VERSION-1-any.pkg.tar.zst` |
| Debian or Ubuntu | `sudo apt install ./8bitdo-linux_VERSION-1_all.deb` |
| Fedora | `sudo dnf install ./8bitdo-linux-VERSION-1*.noarch.rpm` |

Open **PudgyPad** and follow [first setup](../user-guide.md#first-setup). Check [optional tools](../user-guide.md#bluetooth-and-missing-tools) for Bluetooth or TV controls. To run actions after sleep, review [Big Picture and display settings](../user-guide.md#big-picture) before enabling the resume helper.

[Stable and nightly channels](../release-channels.md) · [Build a package](../../packaging/README.md) · [Optional Decky plugin](../decky.md)

## Service and removal

Check the app and resume listener from your desktop account.

```sh
pudgypad status
journalctl --user -u resume-display.service -b
```

If the app doesn’t open, check your default browser and `journalctl --user -u button-buddy-web.service -b`. Let pending work finish before updating or removing the app. For a distribution package, run `pudgypad web-stop` before changing files. It refuses to cancel active or queued work.

[Undo any console settings](../quick-setup.md#console-settings) you no longer want. Removing the app leaves desktop preferences and automatic login in place.
[Remove Plex shortcuts, artwork or templates](../quick-setup.md#plex-htpc) before uninstalling if you no longer want them.

**Before uninstalling**, [turn off any Pro 3 layout](../controllers/pro3.md#turn-off-a-layout), [undo managed USB wake rules](../wake.md#remove-a-plan), [stop controller refresh](../reconnect.md#stop-and-remove-it) and [remove the TV shortcut](../display.md#remove-the-shortcut) if you enabled them.

- **Source checkout** — Run `./uninstall.sh` from the checkout. Your settings stay in place. See [home installation recovery](../home-recovery.md) for backups and interrupted operations.
- **Setup AppImage** — Follow the [AppImage removal steps](../appimage.md#update-or-remove).
- **Distribution package** — Disable [login repair](../customization/settings.md#repair-settings-at-login) with `pudgypad startup disable`, run `pudgypad disable`, then remove `8bitdo-linux` with your package manager.
