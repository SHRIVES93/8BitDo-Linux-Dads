![A pixel penguin in chunky glasses, striped socks and lime Crocs holds a gamepad beside a glowing eight-square heart](assets/8bitdo-linux-banner.png)

<h1 align="center">Button Buddy ’95</h1>

<p align="center">
  <a href="#download-a-preview">Download</a> ·
  <a href="#install-from-a-checkout">Install</a> ·
  <a href="#how-to-get-back-into-a-game">Xbox button</a> ·
  <a href="#configure">Configure</a> ·
  <a href="docs/hardware-notes.md">Hardware notes</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

## Who is this for?

**PC awake, TV still saying “No signal”?** If you play Steam games on a living room Linux PC, Button Buddy ’95 lets you bring the picture back from the couch with your 8BitDo controller. It can also open Steam Big Picture when Linux resumes.

Built by **8BitDo Linux Dads**, an independent community project. We have no affiliation with 8BitDo, Valve or the Linux Foundation.

## How to get back into a game

**Let the controller connect to the 2.4 GHz receiver, then tap Xbox (Guide) once.** On KDE Plasma Wayland, that’s the default in [v0.21.0](https://github.com/SHRIVES93/8BitDo-Linux-Dads/releases/tag/v0.21.0). You can leave your Steam Input layout alone.

<table>
  <tr>
    <td colspan="3"><img src="assets/8bitdo-linux-xbox-steps.png" alt="Turn on the controller, wait for the USB receiver to connect, then tap only the center Xbox button highlighted in green."></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><strong>1. Power on</strong><br>Turn on your controller.</td>
    <td width="34%" valign="top"><strong>2. Connect</strong><br>Wait for the USB dongle to connect.</td>
    <td width="33%" valign="top"><strong>3. Tap Xbox</strong><br>Tap the center button alone.</td>
  </tr>
</table>

All screens go dark for two seconds, then come back on. HDMI audio may pause briefly. Button Buddy refreshes once per connection, so later Xbox presses won’t interrupt your game. Steam can also open Guide on that first tap.

### Set it up once

[Install Button Buddy ’95](#download-a-preview), sign in to KDE Plasma on Wayland and connect your controller. Open **Setup → Quick setup**, review the checks and choose **Apply setup**. Try the Xbox tap while the PC is awake.

**Upgrading from automatic refresh?** Select your controller under **USB & receiver** and choose **Use Xbox button** to switch immediately. To keep refreshing as soon as the controller connects, choose **Refresh on reconnect**. See [trigger options and troubleshooting](docs/reconnect.md).

Want a backup you can use more than once per connection? [Set up the optional Xbox + X shortcut](#set-up-xbox--x) in Steam.

## Before you put the PC to sleep

The Xbox tap refreshes the display once Linux is awake. If the PC is still asleep, wake it first with the power button or a wake-enabled keyboard.

**For controller wake, enable USB wake from sleep in your BIOS/UEFI** if your motherboard offers that setting. The receiver and USB port must also support wake. [Check the firmware and test USB wake](docs/wake.md#check-the-bios-or-uefi-first) before relying on it from the couch.

**We recommend enabling Wake-on-LAN** as a backup if your PC uses Ethernet. [Set up a Home Assistant wake button](docs/wake-on-lan.md) to wake the PC from your phone even if the receiver cannot.

## What we tested

- **Controller and receiver** — 8BitDo Ultimate 3 with an 8BitDo USB receiver (`2dc8:3109`)
- **Graphics and display** — NVIDIA GeForce RTX 4090 connected to a 4K TV over HDMI
- **Desktop** — CachyOS running KDE Plasma on Wayland with Steam open

On this desktop, the owner reported that tapping Xbox after the receiver connected brought the picture back. The v0.21.0 watcher still needs a hardware trial. In [earlier USB wake tests](docs/hardware-notes.md#usb-wake-observations), the Steam Controller Puck woke the PC after we enabled wake on its hub. The 8BitDo receiver didn’t wake it from suspend.

## Download a preview

Check the [changelog](CHANGELOG.md) for recent changes and the [release plan](docs/releases.md) for planned work.

Upgrading from 8BitDo Linux? Look for **Button Buddy ’95** in the applications menu. Use `button-buddy` for new commands. The `8bitdo-linux` package and original command still work. Existing settings and TV shortcuts keep working.

Choose the newest [GitHub prerelease](https://github.com/SHRIVES93/8BitDo-Linux-Dads/releases) or use the home installer below. Use one installation method per machine. For a package, download the matching file and use its actual path in place of the example.

| System | Install a downloaded package |
| --- | --- |
| CachyOS or Arch | `sudo pacman -U ./8bitdo-linux-0.21.0-1-any.pkg.tar.zst` |
| Debian or Ubuntu | `sudo apt install ./8bitdo-linux_0.21.0-1_all.deb` |
| Fedora | `sudo dnf install ./8bitdo-linux-0.21.0-1*.noarch.rpm` |

Prefer a single file? The [Setup AppImage](docs/appimage.md) installs the host tools on x86-64 Linux. The [Flatpak guide](docs/flatpak.md) is an optional Wayland checklist that works alongside the host application.

Your package manager downloads required tools along with Button Buddy. Open **Dependencies** in the app to check extra tools for your desktop, including Plasma display controls. [See what gets installed](docs/dependencies.md).

Already using a system sleep hook to open Steam Big Picture? [Keep the hook](docs/display.md#keep-an-existing-big-picture-hook) and disable the helper's Steam action before enabling the service or running the home installer.

For the separate Steam resume listener, open **Button Buddy ’95 → Service → Enable at login** or run `8bitdo-linux enable` as your desktop user after package installation or upgrade. This restarts the listener with the installed version. Before removing a package, [stop the controller watcher](docs/reconnect.md#stop-and-remove-it), [remove its TV shortcut](docs/display.md#remove-the-shortcut), undo saved wake rules, run `8bitdo-linux disable`, then remove the package with your package manager. The [build guide](packaging/README.md) explains the package formats.

## Install from a checkout

Run these commands as your regular user in a Linux desktop session with Bash, Git and a running systemd user manager. On CachyOS/Arch, Debian/Ubuntu and Fedora, the installer checks for missing tools up front and asks your package manager to download them together. Review the package list and authenticate when requested.

```sh
git clone --branch v0.21.0 https://github.com/SHRIVES93/8BitDo-Linux-Dads.git
cd 8BitDo-Linux-Dads
./install.sh
~/.local/bin/button-buddy status
```

Use `./install.sh --check` for a preview or `./install.sh --yes` to accept the package transaction automatically. Add `--with-steam` only if you want the installer to fetch Steam from Flathub when neither a native nor a Flatpak client is available. See [installation options and offline setup](docs/dependencies.md).

The installer starts a user service and enables it at login. To update, check out a newer release tag and run it again. Existing configuration is preserved. If `~/.local/bin` is outside your PATH, substitute `~/.local/bin/8bitdo-linux` for the command in the examples.

## Set up your controller

Run `8bitdo-linux devices` to inspect connected USB hardware. The [USB guide](docs/usb.md) covers input events, JSON output and loading the existing xpad driver.

Run `8bitdo-linux bluetooth scan` to find a controller. Follow the [connection guide](docs/controllers.md) for the Rare edition and Pro 3, pairing, reconnecting and optional trust.

Use `8bitdo-linux wake PORT --parents` to preview the wake path. Replace `PORT` with a port printed by `devices`. See the [wake guide](docs/wake.md) for optional administrator changes and how to undo any saved rules before uninstalling.

See [controller TV refresh](docs/reconnect.md) to test the Xbox button, choose automatic refresh or stop the watcher.

## Recover a blank TV

On KDE Plasma Wayland, try `8bitdo-linux display wake` first. If the TV stays blank after Linux wakes, try the two-second refresh from the CachyOS setup. It turns **all screens** off and on with `kscreen-doctor` without requesting a resolution change.

```sh
8bitdo-linux display refresh           # preview only
8bitdo-linux display refresh --apply   # run once
```

For automatic refresh, choose **After resume → Plasma display action → Refresh all screens** and save. All automatic display actions are off by default.

## Set up Xbox + X

**Optional Steam Input shortcut.** Already used your [single Xbox tap](#how-to-get-back-into-a-game) and the TV says **No signal** again? Set up Xbox + X to refresh the picture whenever you need it, without reconnecting.

![A frustrated penguin sees “No signal” on his TV. He holds the center Xbox button and taps the blue X button, then pumps a flipper as his Steam Big Picture library reappears.](assets/8bitdo-linux-xbox-x-comic.png)

**Hold Xbox (Guide) and tap the blue X.** With Linux awake and Steam running, the shortcut turns all screens off for two seconds and back on. If Steam Big Picture was already open, it should come back into view. [Opening Big Picture on resume](#configure) is a separate setting.

On **KDE Plasma 6 Wayland**, open **Button Buddy ’95 → Shortcut**. The wizard can create a TV shortcut for your account without a script or a background service. You need `kscreen-doctor` and `busctl`.

1. **Keyboard** — Check **Ctrl+Alt+Shift+R** and choose **Create shortcut**. If the keys already run your TV script, select **Use existing shortcut** to keep it.
2. **Steam Input** — Choose **Open Steam settings** and follow the wizard to assign those keys to **X** in the Guide Button Chord Layout. You save the binding in Steam.
3. **Test** — Try the keyboard shortcut first, then try [Xbox + X](assets/8bitdo-linux-steps.png) with the controller connected. Both should give you the same two-second refresh.

See [setup, troubleshooting and removal](docs/display.md#map-a-controller-shortcut). Your existing Steam layouts and sleep hooks stay under your control.

## Desktop app

Open **Button Buddy ’95** in your application menu or run `button-buddy gui`. The [Setup guide](docs/setup.md) walks you through pairing, the TV shortcut and Big Picture. You can skip it or reopen it anytime. Select **Setup → Advanced → Check compatibility** or run [`button-buddy doctor`](docs/diagnostics.md) to check the current desktop, Steam, receiver and sleep hook. Choose **Dependencies → Install missing packages** to repair a setup. You can also run `8bitdo-linux deps --apply` in a terminal. After a minimal home install, run `./install.sh --features gui` in the checkout to add the desktop launcher.

Use **USB & receiver** to inspect drivers and preview wake settings. **Bluetooth** scans and pairs your selected address. **After resume** configures Steam and KDE actions. **Shortcut** sets up the optional Xbox + X fallback. **Service** shows the listener status, enables or disables it and runs the saved actions on demand. Quick setup can load xpad for a matching unbound interface. Changing USB wake policy requires a separate terminal command.

## Configure

```sh
8bitdo-linux config
8bitdo-linux config RESUME_DELAY=5 STEAM_CLIENT=auto START_STEAM=0
8bitdo-linux resume
```

Settings live at `~/.config/resume-display/config` or under `XDG_CONFIG_HOME`. The listener reads the file at every resume. Use simple `KEY=value` lines. Shell commands are rejected. See the [defaults](config/resume-display.conf.example).

- Set `START_STEAM=1` to launch Steam even if closed. The default only requests Big Picture from a running client. Choose `auto`, `native` or `flatpak` for `STEAM_CLIENT`. Set `OPEN_STEAM_BIG_PICTURE=0` to skip Steam entirely.
- Choose a delay from 0 to 60 seconds. The manual `resume` command runs the configured actions immediately.
- **Changing resolution can cause loud HDMI audio noise.** The [CachyOS reference PC](docs/hardware-notes.md#hdmidisplay-observations) now uses a DPMS refresh script and the owner reports quiet operation. Earlier mode changes produced a loud soundbar pop even with software mute.

## Service and removal

```sh
8bitdo-linux status
journalctl --user -u resume-display.service -b
8bitdo-linux disable
8bitdo-linux enable
```

To remove a home installation, run `./uninstall.sh` in the checkout. It keeps your settings. See [home backups and recovery](docs/home-recovery.md) for the log, restore steps and handling edited files.

## Support and contributions

To record a controller test, run `button-buddy hardware new ~/controller-test.json` and follow the [two-cycle field checklist](docs/hardware-notes.md#field-reports). The report stays on your computer until you choose to share it.

See the [contributing guide](CONTRIBUTING.md) for reporting hardware results and [reference observations](docs/session-notes.md) for the original CachyOS setup. Code is available under the [MIT License](LICENSE).

If this project is useful to you, voluntary donations are welcome through [Venmo](https://account.venmo.com/u/shrives93) or [PayPal](https://paypal.me/SHRIVES93). Donations are optional and do not affect your rights under the MIT License.

## Please consider donating to the following locations

Sometimes you’ve got just enough time before bedtime for one more race. We built Button Buddy ’95 so you can spend those minutes playing. If you’d like to help more kids and parents share moments like that, here are three efforts we love.

| | How you can help |
|:---:|:---|
| [<img src="https://images.squarespace-cdn.com/content/v1/5e69254a1acb4f4acc60c68d/81a17e53-3370-4eba-9d4a-5d84bf39207a/rgg-logo_nav-padded.png?format=1500w" width="150" alt="Raising Good Gamers">](https://www.raisinggoodgamers.com/) | **[Raising Good Gamers](https://www.raisinggoodgamers.com/)**<br>Helps parents choose games, set healthy boundaries, and talk with kids about playing online. [Donate to Games for Change](https://www.gamesforchange.org/campaigns/donate/), which runs the initiative. |
| [🎮 **Gamers Gift** 🎁](https://gamersgift.org/) | **[Gamers Gift](https://gamersgift.org/)**<br>Brings consoles and other technology to children in hospitals and foster homes. [Give money or equipment](https://gamersgift.org/#donate). |
| [<img src="https://focusonfathers.phmc.org/images/Focus-on-Fathers-horiz_rgb.jpg" width="150" alt="Focus on Fathers">](https://focusonfathers.phmc.org/what-we-do) | **[Focus on Fathers](https://focusonfathers.phmc.org/what-we-do)**<br>Organizes outings in Philadelphia where dads and kids can spend time together. [Ask how to support the program](https://focusonfathers.phmc.org/contact-us). |

*We’re independent fans of these programs. Gifts go through the organizations directly.*

## AI disclosure and a note from a tired dad

I used AI to help develop Button Buddy ’95, write the documentation, and create the artwork. I feel a little guilty about the energy and other resources that took.

I spent hours trying to get this working on my own. With kids, a full-time job, spending time with and supporting my amazing wife, and keeping the house somewhat in order, time to play was already hard to come by. More nights than I can count, I’d finally sit down on the couch, spend the whole evening troubleshooting, and go to bed without playing a single game.

All I wanted was to pick up my 8BitDo controller and play on my Linux desktop from the living room couch for less than the cost of a Steam Controller.

If you’re another tired adult, especially a parent who just got the kids to bed, I hope this gives you a little relief and some good vibes. If even one of you gets to spend that time playing a game, I think it was worth it.

Peace, Love and call your parents <3

-Chris (@SHRIVES93) Shriver

---

<p align="center">
  <a href="assets/8bitdo-linux-icon.png"><img src="assets/8bitdo-linux-icon.png" width="96" height="96" alt="The bespectacled penguin in lime Crocs hugs a pixel heart"></a>
  <br>
  <a href="assets/8bitdo-linux-icon.png">Profile icon (500 × 500)</a> ·
  <a href="assets/8bitdo-linux-banner.png">Banner</a> ·
  <a href="assets/8bitdo-linux-social.png">Social preview</a>
</p>
