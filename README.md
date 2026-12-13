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

**Button Buddy ’95** helps you connect an 8BitDo controller, refresh a blank TV from the couch and open Steam Big Picture when your Linux PC wakes up.

Built by **8BitDo Linux Dads**, an independent community project. We have no affiliation with 8BitDo, Valve or the Linux Foundation.

**Preview software.** The resume helper listens for logind's wake event in your desktop session. It can ask Steam to open Big Picture after Linux wakes. The controller, receiver, USB path and firmware determine whether pressing a button can wake the computer. See the [hardware notes](docs/hardware-notes.md) and [release plan](docs/releases.md). Find each upgrade in the [changelog](CHANGELOG.md).

## Who is this for?

If you play Steam games on a Linux PC connected to your TV, you’ve probably had this happen. You settle into the couch, the PC wakes up, and the TV still says **No signal**. Button Buddy ’95 lets you bring the picture back with your controller and get straight into Steam Big Picture without reaching for a keyboard.

## Before you put the PC to sleep

**For controller wake, enable USB wake from sleep in your BIOS/UEFI** if your motherboard offers that setting. The receiver and USB port must also support wake. [Check the firmware and test USB wake](docs/wake.md#check-the-bios-or-uefi-first) before relying on it from the couch.

**We recommend enabling Wake-on-LAN** as a backup if your PC uses Ethernet. [Set up a Home Assistant wake button](docs/wake-on-lan.md) to wake the PC from your phone even if the receiver cannot.

## How to get back into a game

**Connect the controller to the dongle, then tap Xbox once.** The first standalone press and release after connection refreshes the TV. Connecting alone leaves the screen unchanged. Later taps stay available for Steam until the next connection.

1. [Install Button Buddy ’95](#download-a-preview) and sign in to Plasma Wayland. Turn on the controller and wait for its USB receiver to connect.
2. Open **Setup → Quick setup**, review the plan and choose **Apply setup**. Upgrading from the automatic watcher? Apply setup again to restart it with the new trigger.
3. With Linux awake, press and release **Xbox (Guide)** by itself. All screens switch off for two seconds and come back on. HDMI audio may briefly cut out.

Steam can also respond to the same tap. You can [choose automatic refresh on reconnect](docs/reconnect.md#automatic-reconnect-instead) or keep your [Xbox + X shortcut](#set-up-xbox--x) as a fallback. The PC must already be awake for the watcher to run.

<details>
<summary>Optional Steam Input fallback · Xbox + X</summary>

<table>
  <tr>
    <td colspan="3"><img src="assets/8bitdo-linux-steps.png" alt="The penguin powers on the controller, connects to the USB receiver, then uses the highlighted Xbox and X buttons."></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><strong>1. Power on</strong><br>Leave the USB receiver plugged into your PC and turn on your 8BitDo controller.</td>
    <td width="34%" valign="top"><strong>2. Wait for connection</strong><br>Let the controller reconnect to the receiver before you press either button.</td>
    <td width="33%" valign="top"><strong>3. Hold Xbox and press X</strong><br>Hold the Xbox (Guide) button, then tap the blue X button once.</td>
  </tr>
</table>

Set up the shortcut in Steam Input before using this fallback.

**PC still asleep?** Wake it with the power button or a wake-enabled keyboard, then repeat step 3. Steam Input can only run the shortcut once Linux is awake.

</details>

## What we tested

- **Controller and receiver** — 8BitDo Ultimate 3 with an 8BitDo USB receiver (`2dc8:3109`)
- **Graphics and display** — NVIDIA GeForce RTX 4090 connected to a 4K TV over HDMI
- **Desktop** — CachyOS running KDE Plasma on Wayland with Steam open

In our [USB wake tests](docs/hardware-notes.md#usb-wake-observations), the Steam Controller USB Puck woke the PC after we enabled wake on its USB hub. The 8BitDo receiver couldn’t wake that same PC from suspend.

## Download a preview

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

For automatic actions, open **Button Buddy ’95 → Service → Enable at login** or run `8bitdo-linux enable` as your desktop user after package installation or upgrade. This restarts the listener with the installed version. Before removing a package, [remove its TV shortcut](docs/display.md#remove-the-shortcut), undo saved wake rules, run `8bitdo-linux disable`, then remove the package with your package manager. The [build guide](packaging/README.md) explains the package formats.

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

On **KDE Plasma 6 Wayland**, open **Button Buddy ’95 → Shortcut**. The wizard can create a TV shortcut for your account without a script or a background service. You need `kscreen-doctor` and `busctl`. The shortcut works while Linux is awake.

1. **Keyboard** — Check **Ctrl+Alt+Shift+R** and choose **Create shortcut**. If the keys already run your TV script, select **Use existing shortcut** to keep it.
2. **Steam Input** — Choose **Open Steam settings** and follow the wizard to assign those keys to **X** in the Guide Button Chord Layout. You save the binding in Steam.
3. **Test** — Try the keyboard first. With Steam running, hold **Xbox** and press **X**. All screens should go dark for two seconds and come back.

See [setup, troubleshooting and removal](docs/display.md#map-a-controller-shortcut). Your existing Steam layouts and sleep hooks stay under your control.

## Desktop app

Open **Button Buddy ’95** in your application menu or run `button-buddy gui`. The [Setup guide](docs/setup.md) walks you through pairing, the TV shortcut and Big Picture. You can skip it or reopen it anytime. Select **Setup → Advanced → Check compatibility** or run [`button-buddy doctor`](docs/diagnostics.md) to check the current desktop, Steam, receiver and sleep hook. Choose **Dependencies → Install missing packages** to repair a setup. You can also run `8bitdo-linux deps --apply` in a terminal. After a minimal home install, run `./install.sh --features gui` in the checkout to add the desktop launcher.

Use **USB & receiver** to inspect drivers and preview wake settings. **Bluetooth** scans and pairs your selected address. **After resume** configures Steam and KDE actions. **Shortcut** guides you through controller setup for a blank TV. **Service** shows the listener status, enables or disables it and runs the saved actions on demand. Quick setup can load xpad for a matching unbound interface. Changing USB wake policy requires a separate terminal command.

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
