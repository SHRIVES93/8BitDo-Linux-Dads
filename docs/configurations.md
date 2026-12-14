# Tested setup and adjacent configurations

I built Button Buddy around the hardware I have. The
[reference hardware and observations](hardware-notes.md) describe what I have
personally tried, including the things that did not work and the app versions
that were actually tested.

I use AI assistance to develop the project and its automated tests. Those tests
use Linux containers, simulated inputs and selected real software components.
**I have not personally tested the adjacent configurations below.** They are
starting points for trying Button Buddy on another system, with the available
software checks and remaining gaps made explicit.

Passing a package build or a simulated test does not establish that your PC
wakes, your TV recovers, HDMI audio works or Steam receives controller input.
Those need separate observations on the actual equipment.

## What each kind of evidence means

| Evidence | What it establishes |
| --- | --- |
| Maintainer observation | A result recorded on the [reference setup](hardware-notes.md), for the stated connection, feature and revision. |
| Automated check | The named software behavior passed in the recorded test environment. It is not a physical compatibility result. |
| Starting configuration | A proposed combination based on the implementation and distribution documentation; physical results are unverified. |
| Community report | A contributor's recorded result for their exact setup and build. Attribute the report and keep its failures and untested features visible. |

No additional distribution is being presented as community-confirmed here.
The [reviewed controller observations](controllers/README.md) remain the source
for reported device results. A USB ID can describe a connection mode and is not
proof of a unique controller model.

## Starting configurations

For an initial comparison, keep the controller, 2.4 GHz receiver and XInput mode
from your working setup and change the distribution first. Changing the GPU,
controller model, firmware, hub, Bluetooth transport or desktop adds another
variable to report. None of these recipes promises hardware wake.

| Distribution and session | Starting route | Existing automated coverage and limits |
| --- | --- | --- |
| Arch Linux, Plasma 6 Wayland | Native Arch package or home install; follow the Plasma path below. | Arch container checks dependencies, home installation and the Plasma shortcut service. No complete desktop or hardware trial. |
| Fedora KDE Plasma Desktop, Plasma 6 Wayland | Native RPM or home install; follow the Plasma path. | Fedora container checks dependencies and home installation and builds the RPM. The KDE session itself is untested. |
| Debian 13, Plasma 6 Wayland | Native Debian package or home install; follow the Plasma path. | Debian 13 container checks dependencies and home installation. No Plasma desktop or hardware trial. |
| Kubuntu 26.04 LTS, Plasma 6 Wayland | Native Debian package or home install; follow the Plasma path. | Candidate only: CI's Ubuntu 24.04 image does not test Kubuntu 26.04 or its desktop. |
| Ubuntu 24.04 GNOME or Fedora GNOME | Native package or home install; follow the partial-feature path below. | Ubuntu/Fedora container checks cover installation components, not GNOME, Steam or physical input. |
| Linux Mint with Cinnamon | Debian package or home install; follow the partial-feature path. | Candidate only: related APT package handling does not establish Mint or Cinnamon compatibility. No Mint image in CI. |
| Bazzite KDE Desktop Mode or SteamOS Desktop Mode | Exploratory: inspect host prerequisites and the actual desktop/session before choosing any feature. | No exact-image CI or physical result. Automatic system package installation is intentionally disabled on detected immutable hosts. |

Distribution facts behind these choices: [Arch's KDE guide](https://wiki.archlinux.org/title/KDE),
[Fedora's Plasma 6 Wayland transition](https://fedoraproject.org/wiki/Changes/KDE_Plasma_6),
[Debian 13's Plasma 6 release notes](https://www.debian.org/releases/trixie/release-notes/whats-new.html)
and [Kubuntu 26.04's Plasma 6 Wayland release notes](https://www.kubuntu.org/news/kubuntu-26-04-release-notes/).
Kubuntu 24.04 instead ships [Plasma 5.27](https://www.kubuntu.org/news/kubuntu-24-04-lts-noble-numbat-released/);
its package availability does not satisfy the Plasma 6 shortcut wizard.

### Plasma path

1. Use the existing [installation guide](getting-started/install.md) for your
   package format or source checkout. Record the app version and commit.
2. Sign into a local **Plasma 6 Wayland** desktop with its systemd user manager.
   Run `button-buddy deps --check` and `button-buddy doctor` to inspect the host.
   Installing KScreen alone does not create a Plasma session.
3. Connect the receiver, turn on the controller in XInput mode and confirm
   physical gamepad input. Follow [first setup](user-guide.md#first-setup) and
   review the proposed changes. `button-buddy setup --check` previews the same
   plan from a terminal.
4. Test the chosen controller trigger while Linux is awake. Record TV recovery,
   audio and Steam input separately. Test suspend only after checking the
   [hardware wake prerequisites](wake.md), with another way to wake the PC.

Use your existing native Steam installation or Steam installed through Flatpak.
Record which client you used; support in the launcher code is not a physical
test of either client on your distribution. **Flatpak Steam remains usable with
the host app.** It is separate from Button Buddy's retired
[Flatpak checklist application](flatpak.md). The optional
[Decky interface](decky.md) has its own validation requirements.

### Partial-feature path for GNOME, Cinnamon and other desktops

The implementation exposes USB inspection, BlueZ Bluetooth controls and Steam
resume actions independently of the Plasma display tools. Treat these as
features to evaluate on your desktop. TV refresh, the controller TV watcher and
the managed Xbox/Guide/Home + X shortcut are not provided for these desktop sessions.

If you are moving an existing Plasma installation, **before leaving Plasma**,
turn off controller refresh under **USB & receiver** and remove its managed TV
shortcut through the [shortcut controls](display.md#remove-the-shortcut).
Shortcut removal needs the running Plasma session. Choose **Leave screens
unchanged** under **After resume** and save before carrying settings across.

1. Follow the [installation guide](getting-started/install.md). A source install
   can select `./install.sh --features gui,bluetooth,usb`; this does not request
   Plasma display packages. The home installer enables the resume service, so
   review existing Steam hooks and your saved preferences as that guide directs.
2. Open **Customize → After resume**, choose **Leave screens unchanged** and
   save.
3. Use **Customize → USB & receiver** or **Bluetooth** for individual controls.
   Skip Home's automatic TV setup because it requires Plasma Wayland.
4. Start your chosen Steam client, then review the optional Big Picture choices
   under **After resume**. Use **Test resume actions** while awake before a suspend
   trial. Set **Run actions after resume** to match whether you want that behavior. The
   [settings reference](customization/settings.md#resume-actions) owns these controls.

A successful Steam request after Linux has resumed does not mean the controller
can wake the computer. Keep those results separate in your report.

### Immutable hosts and dedicated Gaming Mode

Bazzite and SteamOS need their own installation and session trials. Start with
`./install.sh --check` from a checkout in Desktop Mode. Missing host dependencies
must be handled through the distribution's supported process; the home installer
and Setup AppImage do not supply a complete desktop or bypass this requirement.
See [Bazzite's software guidance](https://docs.bazzite.gg/Installing_and_Managing_Software/software-intro/)
and [Valve's Desktop Mode FAQ](https://help.steampowered.com/en/faqs/view/671A-4453-E8D2-323C).

A Plasma Desktop Mode result does not establish a result in dedicated Gaming
Mode. Record the session used. The [Decky preview guide](decky.md) describes its
current scope; installing Decky does not add a display backend or hardware wake.

## What the automated checks actually cover

This table describes the configured coverage in the repository. Check the
[workflow runs](https://github.com/SHRIVES93/button-buddy-95/actions) for the result
and exact commit you intend to install. Moving image tags are not fixed distro
versions; preserve the image version or digest when recording a test result.

| Environment | Checks configured |
| --- | --- |
| `ubuntu-latest` runner | Python unit/regression tests, Tk widgets under Xvfb and source archive creation. Hardware and external processes are simulated where required. |
| `debian:13-slim` and `ubuntu:24.04` containers | Real dependency downloads; home installation, settings preservation, failed-activation rollback, offline reinstall and removal. The Debian package is built separately on the Ubuntu runner. |
| `fedora:latest` container | The same dependency/home-install checks plus RPM creation. |
| `archlinux:base-devel` container | The same dependency/home-install checks, Arch package/AUR recipe creation and the shortcut-service exercise described below. |
| `ubuntu-24.04` runner, Setup AppImage job | Installer packaging and extracted command checks. |
| `ubuntu-24.04` runner, Decky job | Adapter/frontend tests, type checking, plugin packaging, archive boundaries and checksums. No live Steam or controller navigation. |

The [dependency smoke test](https://github.com/SHRIVES93/button-buddy-95/blob/main/tests/dependencies-smoke.sh) uses real packages
and installation files but **stubs `systemctl`** for the user manager. It does
not boot the distribution or demonstrate a real suspend/resume service cycle.
The [Arch shortcut smoke test](https://github.com/SHRIVES93/button-buddy-95/blob/main/tests/plasma-smoke.sh) runs the real Plasma 6
shortcut registration service under Xvfb with a dummy Wayland value and a
**stubbed `kscreen-doctor`**. It checks registration, persistence, invocation and
removal; it does not run a full compositor or refresh a physical display.

The definitions live in [Linux packages](https://github.com/SHRIVES93/button-buddy-95/blob/main/.github/workflows/packages.yml),
[Setup AppImage](https://github.com/SHRIVES93/button-buddy-95/blob/main/.github/workflows/portable.yml) and
[Decky](https://github.com/SHRIVES93/button-buddy-95/blob/main/.github/workflows/decky.yml). These checks do not validate firmware,
USB remote wake, GPU drivers, HDMI handshakes, soundbars or real Steam input.

## Contribute a working configuration or a useful failure

If you can improve a recipe or confirm a setup on real equipment, please send a
pull request or open a [controller/configuration report](https://github.com/SHRIVES93/button-buddy-95/issues/new?template=controller-report.md).
Follow the existing [two-trial field checklist](hardware-notes.md#field-reports).
Include the exact Button Buddy version and commit, distribution and kernel,
desktop/version/session, GPU/driver, Steam installation type, controller and
receiver models/firmware, connection mode and USB/hub path. Record unknowns as
unknown; include the settings or workaround that made the difference.

Report receiver connection, OS wake source, picture, audio, Steam input and Big
Picture requests separately. Keep failed and untested outcomes visible. A report
should identify the tested build and configuration instead of marking an entire
distribution or controller family as working. Review attachments for personal
information and use the [contribution workflow](../CONTRIBUTING.md) for changes.

[Back to the guides](README.md)
