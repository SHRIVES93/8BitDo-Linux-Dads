<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Install or repair dependencies

**Installing from source?** Run `./install.sh` as your desktop user in the [checkout](getting-started/install.md#install-from-a-checkout) or unpacked release. The installer can fetch Python. It checks all selected features, requests missing packages together and checks again before copying the app.

**Missing a tool?** Follow the [in-app repair steps](user-guide.md#bluetooth-and-missing-tools) or use the terminal. The first command checks your system. The second requests installation.

```sh
pudgypad deps --check
pudgypad deps --apply
```

Checking uses only local information. A check exits with status 1 if any selected requirement is missing. Rerunning the repair skips tools already present. It leaves your controller bindings, wake rules and listener settings alone.

## Optional: Steam Big Picture / Decky

[Adding Plex to Big Picture](user-guide.md#plex-in-big-picture) needs the native Steam client and Flatpak for Plex HTPC. Choose that option separately in the browser app. The installer’s `--with-steam` option can install Steam as a Flatpak, which cannot use this shortcut.

The [Decky check](diagnostics.md#optional-decky-check) reports Loader and plugin status. It never installs or restarts Decky. To include this report with the dependency check, run the command below.

```sh
pudgypad deps --check --with-decky
```

The exit status reflects only the required tools for the selected features.

## What gets downloaded

Distribution packages ask your package manager for the desktop, Bluetooth and USB runtime dependencies. Use the repair command for optional tools such as Plasma display control or a missing `sudo`. The home installer checks the first four groups by default. It adds display control on KDE Plasma. Only the optional [Pro 3 layout](controllers/pro3.md) needs the `pro3` group. To check it separately, run `pudgypad deps --features pro3 --check`.

| Group | What it checks | CachyOS / Arch | Debian / Ubuntu | Fedora |
| --- | --- | --- | --- | --- |
| `core` | Python 3.9+, session tools and D-Bus | python, systemd, glib2 | python3, systemd, libglib2.0-bin | python3, systemd, glib2 |
| `gui` | Default browser opener (`xdg-open`) | xdg-utils | xdg-utils | xdg-utils |
| `bluetooth` | BlueZ daemon and controller tools | bluez, bluez-utils | bluez | bluez |
| `usb` | Module and wake utilities, system Python and graphical authorization | kmod, systemd, sudo, python, polkit | kmod, udev, sudo, python3, pkexec | kmod, systemd-udev, sudo, python3, polkit |
| `pro3` | Optional Pro 3 gamepad input and virtual output | python-evdev | python3-evdev | python3-evdev |
| `display` | `kscreen-doctor` | libkscreen | libkscreen-bin or libkf5screen-bin | libkscreen |

The source installer needs Bash and a running systemd user session. It also checks basic utilities from coreutils, grep and sed. Your distribution may pull in additional dependencies. The TV shortcut needs a running Plasma 6 Wayland desktop. Installing KScreen alone cannot provide that session.

Choose a default browser in your desktop settings. The check verifies that `xdg-open` is available. You still need a working browser. The interface and Python server are bundled, so launching PudgyPad requires no Node.js, npm, pip or network access. Installation leaves your browser choice alone.

Distribution packages include the root-owned USB wake helper. Home and Setup
AppImage installations carry its source and request system installation when
you first apply a wake choice. A running desktop authentication agent handles
the approval. See [wake authorization and recovery](wake.md#change-wake-in-the-app).

## Choose a smaller setup

| Goal | Command from the checkout |
| --- | --- |
| Preview without making changes | `./install.sh --check` |
| Accept the package transaction automatically | `./install.sh --yes` |
| Request only core tools | `./install.sh --minimal` |
| Set up the browser app and TV refresh only | `./install.sh --features gui,display` |
| Also fetch Steam if missing | `./install.sh --with-steam` |
| Install offline with existing core tools | `./install.sh --no-deps` |

The home installer enables the resume listener unless you run a preview. It
installs the application shortcut even with a minimal selection. Opening the
shortcut needs the `gui` tools and a configured browser. The browser service
starts only when opened and is independent of resume actions. Use `--no-deps`
on its own. A repair accepts the same feature selection, for example
`pudgypad deps --apply --features usb,bluetooth`. Core is always included.

## Downloads and authorization

- System packages come from your configured pacman, APT or DNF repositories. A terminal install may refresh the APT index if a package has no candidate. The helper does not request a full system upgrade or add system repositories.
- Run as your regular user. Only the package manager needs administrator access. The desktop uses polkit through `pkexec`. The terminal uses `sudo` or falls back to `pkexec`. The `--yes` flag accepts package prompts. Authentication and distribution-specific questions can still appear.
- **Steam is optional.** With `--with-steam`, PudgyPad first looks for a native launcher or an installed Steam Flatpak. If both are absent, it requests Flatpak if needed and installs [Steam from Flathub](https://flathub.org/apps/com.valvesoftware.Steam) for your account. This can add a per-user Flathub remote and download runtimes. Open Steam and sign in yourself.
- A successful check verifies tool availability. Enable Bluetooth in your desktop settings before pairing. Loading xpad, pairing controllers, enabling USB wake and editing Steam Input layouts remain separate steps.

## If a download fails

Check your connection and the error from your package manager. Let any other package transaction finish, then rerun the same command. If the desktop reports an unavailable package, try `pudgypad deps --apply` so APT can refresh its index. If Python is missing, try again outside a virtual environment with the distribution's Python on your PATH.

On distributions without automatic package installation and detected immutable systems such as SteamOS or Bazzite, use the check to identify missing tools and install them through the distribution's supported method. The helper skips automatic system package installation there. See [configuration starting points and testing limits](configurations.md) before choosing a setup. Removing PudgyPad leaves shared system packages and Steam installed.
