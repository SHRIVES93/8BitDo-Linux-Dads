# Button Buddy ’95 Guide for Wayland

The Flatpak is a GTK checklist for connecting a controller, setting up the host helper and testing an Xbox tap after connection. It can copy commands to your clipboard. Run those commands in a host terminal after [installing the Linux helper](../README.md#download-a-preview). The checklist resets each time the guide closes.

The guide requests only the Wayland display socket. It cannot run host commands, read your home directory, talk directly to USB devices or modify system services. The link to the Linux helper opens through the desktop portal. Hardware access, package installation and wake configuration stay with the separately installed helper. This preview has no marketplace listing.

## Install

Use the downloaded bundle for your architecture. Review the checksum and any prompt to install the GNOME runtime from Flathub.

```sh
flatpak install --user --bundle ./ButtonBuddy-Guide-*.flatpak
flatpak run io.github.SHRIVES93.ButtonBuddy.Guide
```

Check the permissions with `flatpak info --user --show-permissions io.github.SHRIVES93.ButtonBuddy.Guide`. Remove the guide with `flatpak uninstall --user io.github.SHRIVES93.ButtonBuddy.Guide`. This leaves the host helper and controller settings in place.

## Build

Use Linux with Git, Bash, Flatpak, desktop-file-utils, AppStream, ImageMagick and GNU coreutils. The following commands add the user Flathub remote if necessary, download the runtime and SDK and build the committed guide.

```sh
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user flathub org.gnome.Platform//50 org.gnome.Sdk//50
bash packaging/flatpak/build.sh
```

The build validates the desktop entry and AppStream metadata and places the bundle and checksum in `dist/`. The portable package workflow tests a GTK window under Xvfb and installs the resulting bundle on a disposable Linux runner. Validate the Wayland desktop and clipboard on a real session before advertising hardware support.
