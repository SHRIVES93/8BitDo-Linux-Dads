# Button Buddy ’95 Setup for x86-64 Linux

The Setup AppImage carries a copy of the home installer, the compiled browser
interface and its pinned Python server. On first launch from a graphical desktop,
it shows the package plan through KDialog, Zenity or Python Tk and opens the
installed browser app after installation. Linux may ask for authentication.
Python Tk is optional when KDialog or Zenity is available; it is not required by
the browser interface. The AppImage opens a compatible home or native installation
when available. If your file manager cannot launch it or the desktop lacks a
supported dialog, launch it from a desktop terminal to review installation for
your account. The app, service and TV shortcut need permanent executable paths
after the image closes.

```sh
chmod +x ButtonBuddy-Setup-*-x86_64.AppImage
./ButtonBuddy-Setup-*-x86_64.AppImage --install --check
./ButtonBuddy-Setup-*-x86_64.AppImage --install
```

Choose one matching image. For upgrades of an existing home installation, repeat
the last command. The installer asks you to finish active browser work
before replacing files; retry once that work has completed. For a native
installation, run `button-buddy web-stop` in your desktop terminal and use your
distribution package manager instead. The installer checks dependencies and
enables the resume listener; the browser service starts on demand. Review any
existing Steam sleep hook first. Follow [the installation guide](dependencies.md)
for offline options and administrator prompts.

You can run `devices`, `status`, `deps` and `--version` directly from the image on a host with Python 3.9+. For a system without FUSE, put `--appimage-extract-and-run` before the arguments. To remove a home installation, undo saved TV shortcuts and wake rules first, then pass `--uninstall`. Removing the downloaded image alone leaves the installed files in place.

## Build

On x86-64 Linux install Git, curl, tar, desktop-file-utils, Python 3.9+, Bash, coreutils and squashfs-tools. Run `bash packaging/appimage/build.sh` at the repository root. It exports the current commit, verifies the [AppImage type 2 runtime](https://github.com/AppImage/type2-runtime/releases/tag/20251108) with a pinned digest, runs two smoke tests without FUSE and writes an image and checksum to `dist/`. The image depends on your host's systemd user session, Python and desktop tools.
