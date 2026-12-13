<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Install or repair dependencies

**First install from source** — Open a terminal in the [checkout](../README.md#install-from-a-checkout) or unpacked release and run `./install.sh` as your desktop user. The installer can fetch Python itself. It checks every selected feature before copying the app, groups missing packages into one install request and checks again after the download.

**Already installed** — Open **Button Buddy ’95 → Dependencies**. Select the features you use, choose **Check again**, review the list and select **Install missing packages**. If your desktop cannot authorize the request, choose **Copy terminal command**. You can also run these commands directly.

```sh
8bitdo-linux deps --check
8bitdo-linux deps --apply
```

Checking uses only local information. A check exits with status 1 if any selected requirement is missing. Rerunning the repair skips tools already present. It leaves your controller bindings, wake rules and listener settings alone.

## Optional: Steam Big Picture / Decky

**Unreleased source preview.** The Dependencies page includes a separate **Optional: Steam Big Picture / Decky** section for the [Button Buddy plugin](decky.md). Opening the page or choosing **Check again** checks Decky Loader and the Button Buddy plugin files using local information. Choose **Check Decky again** after installing or repairing either one.

The report distinguishes a running, stopped or failed Loader service from a missing or unverifiable installation. It also checks whether the Button Buddy plugin files are installed, missing, incomplete or unverifiable, and shows their version when it can read valid package metadata. A running service still needs a working Decky tab in Steam; detected plugin files still need to be enabled and loaded there.

Use **Decky install / recovery** to open the upstream instructions, or **Button Buddy plugin guide** for the matching plugin download and setup steps. The check does not install Decky, install the plugin, restart services or request administrator access. Missing Decky leaves the desktop app usable and does not add packages to **Install missing packages** or change the core dependency result.

To include the same optional report in a terminal check:

```sh
button-buddy deps --check --with-decky
```

The exit status still describes the selected core requirements; an optional Decky warning does not make that check fail. See [Decky check results](decky.md#check-decky-from-the-desktop) for the supported layouts and limits.

## What gets downloaded

Native packages ask your package manager for the desktop, Bluetooth and USB runtime dependencies. Use the repair command for optional tools such as Plasma display control or a missing `sudo`. The home installer checks all the groups below by default and includes display control when it detects KDE Plasma.

| Group | What it checks | CachyOS / Arch | Debian / Ubuntu | Fedora |
| --- | --- | --- | --- | --- |
| `core` | Python 3.9+, session tools and D-Bus | python, systemd, glib2 | python3, systemd, libglib2.0-bin | python3, systemd, glib2 |
| `gui` | Desktop app | tk | python3-tk | python3-tkinter |
| `bluetooth` | BlueZ daemon and controller tools | bluez, bluez-utils | bluez | bluez |
| `usb` | Module and wake utilities | kmod, systemd, sudo | kmod, udev, sudo | kmod, systemd-udev, sudo |
| `display` | `kscreen-doctor` | libkscreen | libkscreen-bin or libkf5screen-bin | libkscreen |

The source installer needs Bash and a running systemd user session. It also checks basic utilities from coreutils, grep and sed. Your distribution may pull in additional dependencies. The shortcut wizard needs a running Plasma 6 Wayland desktop. Installing KScreen alone cannot provide that session.

## Choose a smaller setup

| Goal | Command from the checkout |
| --- | --- |
| Preview without making changes | `./install.sh --check` |
| Accept the package transaction automatically | `./install.sh --yes` |
| Request only core tools | `./install.sh --minimal` |
| Set up the desktop app and TV refresh only | `./install.sh --features gui,display` |
| Also fetch Steam if missing | `./install.sh --with-steam` |
| Install offline with existing core tools | `./install.sh --no-deps` |

The home installer enables the user service unless you run a preview. It adds the launcher when Tk is present. Use `--no-deps` on its own. A repair accepts the same feature selection, for example `8bitdo-linux deps --apply --features usb,bluetooth`. Core is always included.

## Downloads and authorization

- System packages come from your configured pacman, APT or DNF repositories. A terminal install may refresh the APT index if a package has no candidate. The helper does not request a full system upgrade or add system repositories.
- Run as your regular user. Only the package manager needs administrator access. The desktop uses polkit through `pkexec`. The terminal uses `sudo` or falls back to `pkexec`. The `--yes` flag accepts package prompts. Authentication and distribution-specific questions can still appear.
- **Steam is optional.** With `--with-steam`, Button Buddy first looks for a native launcher or an installed Steam Flatpak. If both are absent, it requests Flatpak if needed and installs [Steam from Flathub](https://flathub.org/apps/com.valvesoftware.Steam) for your account. This can add a per-user Flathub remote and download runtimes. Open Steam and sign in yourself.
- A successful check verifies tool availability. Enable Bluetooth in your desktop settings before pairing. Loading xpad, pairing controllers, enabling USB wake and editing Steam Input layouts remain separate steps.

## If a download fails

Check your connection and the error from your package manager. Let any other package transaction finish, then rerun the same command. If the desktop reports an unavailable package, try the copied terminal command so APT can refresh its index. If Python or Tk is still missing, try again outside a virtual environment with the distribution's Python on your PATH.

On unsupported distributions and detected immutable systems such as SteamOS or Bazzite, use the check to identify missing tools and install them through the distribution's supported method. The helper skips automatic system package installation there. Removing Button Buddy leaves shared system packages and Steam installed.
