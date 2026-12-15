<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Install or repair dependencies

**First install from source** — Open a terminal in the [checkout](../README.md#install-from-a-checkout) or unpacked release and run `./install.sh` as your desktop user. The installer can fetch Python itself. It checks every selected feature before copying the app, groups missing packages into one install request and checks again after the download.

**Already installed** — Open **Troubleshoot → System checks** and follow the [missing-tools steps](user-guide.md#bluetooth-and-missing-tools). If your desktop cannot authorize the request, choose **Copy terminal command**. The terminal equivalents are:

```sh
button-buddy deps --check
button-buddy deps --apply
```

Checking uses only local information. A check exits with status 1 if any selected requirement is missing. Rerunning the repair skips tools already present. It leaves your controller bindings, wake rules and listener settings alone.

## Optional: Steam Big Picture / Decky

**Available since v0.30.0.** Under **Troubleshoot → System checks**, choose **Check Decky** in **Optional: Button Buddy in Steam** to read the Loader service and Button Buddy plugin status. This optional scan runs separately from package checks. Use **Decky install / recovery** or **Button Buddy plugin guide** for installation instructions, then check again. The [Decky status reference](decky.md#check-decky-from-the-desktop) explains each result and its limits.

Missing Decky leaves the desktop app usable. The check does not install or restart Decky, add it to **Install missing packages**, or change the core dependency result.

To include the same optional report in a terminal check:

```sh
button-buddy deps --check --with-decky
```

The exit status still describes the selected core requirements; an optional Decky warning does not make that check fail.

## What gets downloaded

Native packages ask your package manager for the desktop, Bluetooth and USB runtime dependencies. Use the repair command for optional tools such as Plasma display control or a missing `sudo`. The home installer checks core, gui, Bluetooth and USB by default. It includes display control on KDE Plasma. Choose the Pro 3 group only when using its optional layout helper.

| Group | What it checks | CachyOS / Arch | Debian / Ubuntu | Fedora |
| --- | --- | --- | --- | --- |
| `core` | Python 3.9+, session tools and D-Bus | python, systemd, glib2 | python3, systemd, libglib2.0-bin | python3, systemd, glib2 |
| `gui` | Default browser opener (`xdg-open`) | xdg-utils | xdg-utils | xdg-utils |
| `native-gui` | Optional native fallback (`gui --native`) | tk | python3-tk | python3-tkinter |
| `bluetooth` | BlueZ daemon and controller tools | bluez, bluez-utils | bluez | bluez |
| `usb` | Module and wake utilities, system Python and graphical authorization | kmod, systemd, sudo, python, polkit | kmod, udev, sudo, python3, pkexec | kmod, systemd-udev, sudo, python3, polkit |
| `pro3` | Optional Pro 3 gamepad input and virtual output | python-evdev | python3-evdev | python3-evdev |
| `display` | `kscreen-doctor` | libkscreen | libkscreen-bin or libkf5screen-bin | libkscreen |

The source installer needs Bash and a running systemd user session. It also checks basic utilities from coreutils, grep and sed. Your distribution may pull in additional dependencies. The shortcut wizard needs a running Plasma 6 Wayland desktop. Installing KScreen alone cannot provide that session.

The current source opens the browser interface by default. Configure a default
HTTP browser in your desktop settings; the dependency check verifies its opener,
not that a browser window can be displayed. The compiled interface and pinned
Python server are included, so Node.js, npm, pip and network access are not needed
at launch. Package installation does not choose or replace your browser.
`native-gui` is an explicit transition fallback while physical browser acceptance
is still pending; request it with `button-buddy deps --features native-gui --apply`.

Native packages include the root-owned USB wake helper. Home and Setup
AppImage installations carry its source and request system installation when
you first apply a wake choice. A running desktop authentication agent handles
the approval. See [wake authorization and recovery](wake.md#change-wake-in-the-app).

## Choose a smaller setup

| Goal | Command from the checkout |
| --- | --- |
| Preview without making changes | `./install.sh --check` |
| Accept the package transaction automatically | `./install.sh --yes` |
| Request only core tools | `./install.sh --minimal` |
| Set up the desktop app and TV refresh only | `./install.sh --features gui,display` |
| Also fetch Steam if missing | `./install.sh --with-steam` |
| Install offline with existing core tools | `./install.sh --no-deps` |

The home installer enables the resume listener unless you run a preview. It
installs the application shortcut even with a minimal selection; opening that
shortcut needs the `gui` tools and a configured browser. The browser service
starts only when opened and is independent of resume actions. Use `--no-deps`
on its own. A repair accepts the same feature selection, for example
`button-buddy deps --apply --features usb,bluetooth`. Core is always included.

## Downloads and authorization

- System packages come from your configured pacman, APT or DNF repositories. A terminal install may refresh the APT index if a package has no candidate. The helper does not request a full system upgrade or add system repositories.
- Run as your regular user. Only the package manager needs administrator access. The desktop uses polkit through `pkexec`. The terminal uses `sudo` or falls back to `pkexec`. The `--yes` flag accepts package prompts. Authentication and distribution-specific questions can still appear.
- **Steam is optional.** With `--with-steam`, Button Buddy first looks for a native launcher or an installed Steam Flatpak. If both are absent, it requests Flatpak if needed and installs [Steam from Flathub](https://flathub.org/apps/com.valvesoftware.Steam) for your account. This can add a per-user Flathub remote and download runtimes. Open Steam and sign in yourself.
- A successful check verifies tool availability. Enable Bluetooth in your desktop settings before pairing. Loading xpad, pairing controllers, enabling USB wake and editing Steam Input layouts remain separate steps.

## If a download fails

Check your connection and the error from your package manager. Let any other package transaction finish, then rerun the same command. If the desktop reports an unavailable package, try the copied terminal command so APT can refresh its index. If Python or Tk is still missing, try again outside a virtual environment with the distribution's Python on your PATH.

On distributions without automatic package installation and detected immutable systems such as SteamOS or Bazzite, use the check to identify missing tools and install them through the distribution's supported method. The helper skips automatic system package installation there. See [configuration starting points and testing limits](configurations.md) before choosing a setup. Removing Button Buddy leaves shared system packages and Steam installed.
