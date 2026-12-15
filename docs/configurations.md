# Tested setup and starting configurations

I tested PudgyPad on [my CachyOS PC](hardware-notes.md). **I haven't personally tested the combinations below.** Use them to pick a starting point for your desktop.

## What each kind of evidence means

| Evidence | What it tells you |
| --- | --- |
| Maintainer observation | What I saw on a specific build and connection. Check the [recorded results](hardware-notes.md#compatibility-matrix). |
| Automated check | What the software did in a test environment. I use AI assistance, Linux containers and simulated inputs during development. |
| Starting configuration | A setup worth trying based on the code and distribution documentation. |
| Community report | What a contributor observed on the exact hardware and build they tested. |

Test controller input, PC wake, picture and HDMI audio separately. A passing build cannot confirm any of these physical results. A [receiver's USB ID](controllers/README.md) can identify a connection mode without identifying the exact controller.

## Starting configurations

For comparisons, change one thing at a time. Keep the same controller, receiver, USB path and input mode when trying a different distribution.

| Distribution and session | Where to start | Automated coverage |
| --- | --- | --- |
| Arch Linux, Plasma 6 Wayland | Arch package or home install, then [Plasma setup](#plasma-path) | Arch container, including Plasma shortcut registration |
| Fedora KDE Plasma Desktop, Plasma 6 Wayland | RPM or home install, then [Plasma setup](#plasma-path) | Fedora container and RPM build |
| Debian 13, Plasma 6 Wayland | Debian package or home install, then [Plasma setup](#plasma-path) | Debian 13 container |
| Kubuntu 26.04 LTS, Plasma 6 Wayland | Debian package or home install, then [Plasma setup](#plasma-path) | No Kubuntu image |
| Ubuntu 24.04 GNOME or Fedora GNOME | Distribution package or home install, then [other desktops](#partial-feature-path-for-gnome-cinnamon-and-other-desktops) | Ubuntu and Fedora containers, no GNOME session |
| Linux Mint with Cinnamon | Debian package or home install, then [other desktops](#partial-feature-path-for-gnome-cinnamon-and-other-desktops) | No Mint image or Cinnamon session |
| Bazzite KDE Desktop Mode or SteamOS Desktop Mode | [Inspect the host first](#immutable-hosts-and-dedicated-gaming-mode) | No matching image |

Check your desktop version before setting up shortcuts. [Kubuntu 24.04](https://www.kubuntu.org/news/kubuntu-24-04-lts-noble-numbat-released/) ships Plasma 5.27. The managed TV shortcut needs Plasma 6 Wayland.

Desktop references include [Arch](https://wiki.archlinux.org/title/KDE), [Fedora](https://fedoraproject.org/wiki/Changes/KDE_Plasma_6), [Debian 13](https://www.debian.org/releases/trixie/release-notes/whats-new.html) and [Kubuntu 26.04](https://www.kubuntu.org/news/kubuntu-26-04-release-notes/).

### Plasma path

1. [Install PudgyPad](getting-started/install.md) and sign in to a local **Plasma 6 Wayland** session with a systemd user manager. Run `pudgypad deps --check` and `pudgypad doctor` to check prerequisites.
2. Connect the receiver and turn on the controller in XInput mode. Check gamepad input, then follow [first setup](user-guide.md#first-setup). Use `pudgypad setup --check` for a terminal preview of the TV plan.
3. Test the TV trigger while Linux is awake. Check [USB wake prerequisites](wake.md) before trying sleep and keep a second way to wake the PC handy.

If you use Steam, record whether you installed it through your distribution or Flatpak. The optional [Decky plugin](decky.md) has its own checks.

### Partial-feature path for GNOME, Cinnamon and other desktops

Try USB inspection, BlueZ Bluetooth pairing and Steam resume actions. TV refresh, the controller TV watcher and the managed Xbox/Guide/Home + X shortcut require Plasma Wayland.

1. [Install PudgyPad](getting-started/install.md). From a checkout, `./install.sh --features gui,bluetooth,usb` skips Plasma display packages. The home installer enables the resume helper, so check for [duplicate Steam requests](display.md#keep-an-existing-big-picture-hook) first.
2. Follow [first setup](user-guide.md#first-setup) for your controller. Skip TV setup with **Continue to testing**. Keep all **Settings → Display** actions off.
3. To open Steam on resume, follow [Big Picture setup](user-guide.md#big-picture). Try **Test saved resume routine** while the PC is awake. Test physical wake separately.

### Immutable hosts and dedicated Gaming Mode

On Bazzite or SteamOS, run `./install.sh --check` from a checkout in Desktop Mode. PudgyPad skips automatic package installation on detected immutable hosts. Use [Bazzite's software guidance](https://docs.bazzite.gg/Installing_and_Managing_Software/software-intro/) or [Valve's Desktop Mode FAQ](https://help.steampowered.com/en/faqs/view/671A-4453-E8D2-323C) for missing dependencies.

Record Desktop Mode and Gaming Mode results separately. Installing [Decky](decky.md) does not add a display backend or hardware wake.

## What the automated checks actually cover

Check the [workflow runs](https://github.com/SHRIVES93/pudgypad/actions) for your commit. For a reproducible report, include the container version or image digest when a tag moves.

| Environment | Checks configured |
| --- | --- |
| [Linux packages](https://github.com/SHRIVES93/pudgypad/blob/main/.github/workflows/packages.yml) on Ubuntu | Python tests, virtual displays and source archive creation. Tests simulate hardware where needed. |
| [Browser](https://github.com/SHRIVES93/pudgypad/blob/main/.github/workflows/browser.yml) on Ubuntu 24.04 | Chromium, Firefox and a local systemd user service |
| `debian:13-slim` and `ubuntu:24.04` | Dependency downloads, home install, settings preservation, failed-activation rollback, offline reinstall and removal. The Ubuntu runner builds the Debian package separately. |
| `fedora:latest` | Home installation checks and RPM creation |
| `archlinux:base-devel` | Home installation checks, Arch package and AUR recipe creation, Plasma shortcut checks |
| [Setup AppImage](https://github.com/SHRIVES93/pudgypad/blob/main/.github/workflows/portable.yml) on Ubuntu 24.04 | Installer packaging and extracted command checks |
| [Decky](https://github.com/SHRIVES93/pudgypad/blob/main/.github/workflows/decky.yml) on Ubuntu 24.04 | Adapter and frontend tests, type checks, plugin packaging, archive boundaries and checksums |

The [dependency test](https://github.com/SHRIVES93/pudgypad/blob/main/tests/dependencies-smoke.sh) uses real packages and a simulated user manager. The [Arch shortcut test](https://github.com/SHRIVES93/pudgypad/blob/main/tests/plasma-smoke.sh) runs the Plasma 6 shortcut service under Xvfb with a dummy Wayland value and a simulated `kscreen-doctor`. It checks registration, persistence, invocation and removal without refreshing a physical display.

## Contribute a working configuration or a useful failure

Follow the [two-trial checklist](hardware-notes.md#field-reports) and [share a report](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md). Include the exact build, hardware, connection and any workarounds. Keep failures and untested outcomes visible. Review attachments for private data before sharing. [Documentation fixes](../CONTRIBUTING.md) are welcome too.

[Back to the guides](README.md)
