# PudgyPad Setup for x86-64 Linux

The Setup AppImage installs PudgyPad for your Linux account. Choose an x86-64 image built from the same source as this guide. If you don’t have one, [install from a checkout](getting-started/install.md#install-from-a-checkout).

## Install

1. Open the AppImage from your desktop. If needed, allow it to run as a program in your file manager.
2. Review the package list in the installer dialog. Linux may ask you to approve missing tools.
3. PudgyPad opens in your browser. Follow [first setup](user-guide.md#first-setup) to choose your controller and review any background services.

The graphical installer waits for your setup choices before enabling resume actions on a fresh install. It can also open a compatible installation it finds on this PC.

## Install from a terminal

If KDialog, Zenity and Python Tk are unavailable, open a terminal in the folder containing one matching image. The second command previews dependencies. The last installs PudgyPad and enables the resume listener. [Check any existing Steam sleep hook](display.md#keep-an-existing-big-picture-hook) first.

```sh
chmod +x ButtonBuddy-Setup-*-x86_64.AppImage
./ButtonBuddy-Setup-*-x86_64.AppImage --install --check
./ButtonBuddy-Setup-*-x86_64.AppImage --install
```

Without FUSE, put `--appimage-extract-and-run` before the arguments. With Python 3.9+ you can also run `devices`, `status`, `deps` and `--version` directly from the image. See [offline options and administrator prompts](dependencies.md).

## Update or remove

Let pending work finish before repeating the install command to update a home installation. For a distribution package, use [your package manager](getting-started/install.md#service-and-removal).

To remove the home installation, undo [saved wake rules](wake.md#remove-a-plan) and [TV shortcuts](display.md#remove-the-shortcut), then run the image with `--uninstall`. Deleting the downloaded image alone leaves the installed files in place.

## Build

On x86-64 Linux install Git, curl, tar, desktop-file-utils, Python 3.9+, Bash, coreutils and squashfs-tools. Run `bash packaging/appimage/build.sh` at the repository root. It exports the current commit, verifies the [AppImage type 2 runtime](https://github.com/AppImage/type2-runtime/releases/tag/20251108) with a pinned digest, runs two smoke tests without FUSE and writes an image and checksum to `dist/`. The image depends on your host's systemd user session, Python and desktop tools.
