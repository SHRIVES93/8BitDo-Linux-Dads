![Pudgy with his controller beside the PudgyPad logo and its dangling pixel heart](assets/8bitdo-linux-banner.png)

# PudgyPad

**Less tinkering. More gaming.**

## Who is this for?

The kids are asleep. The dishes are done. You’ve got 45 minutes before you fall asleep on the couch. Let’s spend them playing.

PudgyPad helps your Linux gaming PC feel more like a console. Set up your 8BitDo controller once, bring the TV picture back with a tap and have Steam Big Picture waiting when your PC resumes.

**[Downloads and release status](https://github.com/SHRIVES93/pudgypad/releases) · [Start here: illustrated guide](docs/user-guide.md) · [Customize](docs/customization/README.md) · [Get help](docs/troubleshooting/README.md)**

## What I have actually tested

This project grew out of my own Linux gaming PC. Here is the setup I used:

| Part | My setup |
| --- | --- |
| Linux desktop | CachyOS with KDE Plasma on Wayland and systemd |
| Graphics | NVIDIA RTX 4090 |
| Controller | **8BitDo Ultimate 3-mode Wireless Controller Rare 40th Anniversary Edition** |
| Connection | 2.4 GHz USB receiver, controller in XInput mode; [recorded USB IDs and connection paths](docs/hardware-notes.md#my-hardware-and-software) |
| TV and audio | 4K HDMI TV/display and soundbar |
| Steam | Native Linux Steam in the signed-in desktop session |

The [hardware notes](docs/hardware-notes.md) say exactly what worked, what failed and which version I tried. My personal TV-refresh script and the v0.19.0 packaged reconnect test have recorded results. That does not establish every feature in the current preview, or controller wake from sleep.

**Using a different setup?** The [adjacent configurations](docs/configurations.md) are starting points. My AI-assisted development process uses automated tests and distro containers to check software behavior, installation and packaging. **I have not personally tested those other configurations.** The guide explains which checks exist and which outcomes still need real hardware.

## Download a release

Install the [package for your distribution](docs/getting-started/install.md) or use the [x86-64 Setup AppImage](docs/appimage.md), then follow the **[illustrated first-game guide](docs/user-guide.md#first-setup)**. Home guides you through connected devices, per-device USB wake, optional TV/Steam setup and testing. The desktop opens in TV mode; **Ctrl+Shift+plus** enlarges its controls.

**v0.32.0 is a preview**, with host 0.32.0 and optional Decky plugin 0.1.0. Choose your device once, approve its recommended setup in the app, then answer the guide's test questions. Its [release page](https://github.com/SHRIVES93/pudgypad/releases/tag/v0.32.0) records the exact build and publication status. Hardware wake and physical couch readability still need testing. The plugin remains experimental, and other configurations keep their documented limits. The earlier v0.30.1 stable candidate remains available with its original files and [separate acceptance checklist](docs/release-acceptance-0.30.1.md).

Want a terminal command that stays current? Use the **[stable and nightly installation commands](docs/release-channels.md)**. `nightly-latest` follows the newest published development snapshot after its builds pass. `stable-latest` selects an approved stable release and becomes available only after the first approval. Use the fixed candidate for acceptance testing so a nightly update cannot change the build being tested.

Need a hand in the app? Choose **User guide** or press **F1** for offline help about the current screen.

Steam is optional. Leave it running for Big Picture on resume unless you enable starting it when closed.

### Current development build: local browser interface

Current source opens PudgyPad in your default browser from the existing
applications-menu entry or `pudgypad gui`. The interface and controller
photos are bundled locally. A small service runs as your desktop user on this
PC; closing the tab leaves controller/resume services and an accepted action
running. Reopen the launcher to reconnect. No account, cloud service or Node.js
installation is needed to use it.

The browser interface includes the photo picker, controller labels, reviewed
wake and TV setup, Bluetooth, settings, shortcuts, test history and recovery.
It starts at TV size; **Size** and **Ctrl+Shift+plus/minus** adjust it, and **F1**
opens **Help & recovery**. Saved operation records let it recover results after
a lost connection or service update without repeating commands. The original
interface remains available as `pudgypad gui --native` when Tk is installed.

These are development changes. Existing **v0.32.0** release files retain their
original native interface. Use the [current source guide](docs/user-guide.md)
for this build and the tagged guides for older releases. Automated browser and
package checks do not establish physical wake or TV/audio results; stable
promotion still requires the [exact-build acceptance checks](docs/releases.md).

## How to get back into a game

**Xbox/Guide/Home** means your controller’s system button: use the one labeled Xbox, Guide, or Home on your model. The illustrations show an Xbox-marked example.

<table>
  <tr>
    <td colspan="3"><img src="assets/8bitdo-linux-xbox-steps.png" alt="Turn on the controller, wait for the USB receiver to connect, then tap only the center Xbox/Guide/Home button highlighted in green."></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><strong>1. Power on</strong><br>Turn on your controller.</td>
    <td width="34%" valign="top"><strong>2. Connect</strong><br>Wait for the USB dongle to connect.</td>
    <td width="33%" valign="top"><strong>3. Tap Xbox/Guide/Home</strong><br>Tap the center button alone.</td>
  </tr>
</table>

All screens go dark for two seconds, then come back on. HDMI audio may pause briefly. PudgyPad refreshes once per connection, so later Xbox/Guide/Home presses won’t interrupt your game. Steam can also open Guide on that first tap.

## Before you put the PC to sleep

Try the Xbox/Guide/Home tap with Linux awake first. Waking a sleeping PC also depends on your firmware, USB port and receiver. [Check USB wake or set up a Home Assistant wake button](docs/power/README.md).

<a id="set-up-xbox--x"></a>

## Set up Xbox/Guide/Home + X

TV says **No signal** again? This optional [Steam Input shortcut](docs/display.md#map-a-controller-shortcut) lets you repeat the refresh without reconnecting.

![Our frustrated penguin holds Xbox/Guide/Home and taps X. He cheers when the TV shows his Steam Big Picture library again.](assets/8bitdo-linux-xbox-x-comic.png)

Hold **Xbox/Guide/Home** and tap **X**. This brings an already open Big Picture session back into view. [See the button diagram](assets/8bitdo-linux-steps.png).

## Configure

**“But I actually like tinkering.”** You’re among friends.

| I want to… | Go here |
| --- | --- |
| Refresh the TV automatically on connection | [Controller triggers](docs/reconnect.md) |
| Pair a different controller or check a driver | [Controllers](docs/controllers/README.md) |
| Change Steam, delay or display preferences | [Settings](docs/customization/settings.md) |
| Use PudgyPad inside Steam Big Picture | [Optional Decky plugin preview](docs/decky.md) |
| Research network wake or a physical remote power button | [Wake-on-LAN starting point](docs/wake-on-lan.md) and [copyable AI prompt](docs/wake-on-lan-ai-prompt.md) |
| Fix a problem or restore an install | [Troubleshooting](docs/troubleshooting/README.md) |

## Roadmap

See the [roadmap](docs/roadmap.md) for planned controller support, TV input control and couch projects. [Check current compatibility](docs/controllers/README.md#extended-family) or [help test your setup](docs/hardware-notes.md#field-reports) before relying on a new hardware combination.

## Install from a checkout

[Source installation, upgrades and removal](docs/getting-started/install.md#install-from-a-checkout) · [All guides](docs/README.md) · [Changelog](CHANGELOG.md)

## Support and contributions

If you can contribute fixes or confirm a working setup on another distribution, desktop or controller, **please do**. [Share your configuration and results](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md), including anything that failed or needed a workaround, or [send a pull request](CONTRIBUTING.md). A partial result is useful; leave anything you did not try marked untested.

Help identify complete living-room builds by sharing a [system capability report](docs/hardware-notes.md#system-capability-reports): Wake-on-LAN, USB standby power and wake, and individual HDMI-CEC actions, with the exact hardware and changes required. Reproducible reports can bring a higher-end Steam Machine-style experience closer; a report does not certify an entire hardware family.

We’re independent fans, unaffiliated with 8BitDo, Valve or the Linux Foundation. The source code uses the [MIT license](LICENSE). Bundled manufacturer product photos retain their original rights; see the [controller photo credits](assets/controllers/README.md).

If this project is useful to you, voluntary donations are welcome through [Venmo](https://account.venmo.com/u/shrives93) or [PayPal](https://paypal.me/SHRIVES93). Donations are optional and do not affect your rights under the MIT License.

## Please consider donating to the following locations

![Penguin dad in an open gray cardigan sets up, tweaks his TV, checks the USB receiver, naps, refuels with coffee and plays with his kids.](assets/mascot/dad.png)

Sometimes you’ve got just enough time before bedtime for one more race. We built PudgyPad so you can spend those minutes playing. If you’d like to help more kids and parents share moments like that, here are three efforts we love.

| | How you can help |
|:---:|:---|
| [<img src="https://images.squarespace-cdn.com/content/v1/5e69254a1acb4f4acc60c68d/81a17e53-3370-4eba-9d4a-5d84bf39207a/rgg-logo_nav-padded.png?format=1500w" width="150" alt="Raising Good Gamers">](https://www.raisinggoodgamers.com/) | **[Raising Good Gamers](https://www.raisinggoodgamers.com/)**<br>Helps parents choose games, set healthy boundaries, and talk with kids about playing online. [Donate to Games for Change](https://www.gamesforchange.org/campaigns/donate/), which runs the initiative. |
| [🎮 **Gamers Gift** 🎁](https://gamersgift.org/) | **[Gamers Gift](https://gamersgift.org/)**<br>Brings consoles and other technology to children in hospitals and foster homes. [Give money or equipment](https://gamersgift.org/#donate). |
| [<img src="https://focusonfathers.phmc.org/images/Focus-on-Fathers-horiz_rgb.jpg" width="150" alt="Focus on Fathers">](https://focusonfathers.phmc.org/what-we-do) | **[Focus on Fathers](https://focusonfathers.phmc.org/what-we-do)**<br>Organizes outings in Philadelphia where dads and kids can spend time together. [Ask how to support the program](https://focusonfathers.phmc.org/contact-us). |

*We’re independent fans of these programs. Gifts go through the organizations directly.*

## Meet Pudgy

![Pudgy chases his two laughing sons past controllers scattered on the living room floor. The TV behind them reads “No Signal.”](assets/meet-pudgy.png)

*Tonight, the boys picked tag.*

Pudgy’s a dad of two and your guide to PudgyPad. He’ll help you connect your controller, get the picture back on your TV, and find your way into a game. I spent enough nights figuring this stuff out for both of us.

When you see [**Pudgy Approved**](docs/pudgy-approved.md), it means I’ve personally tested that feature on the setup listed. You can see exactly what worked, what didn’t, and what I still need to test.

## AI disclosure and a note from a tired dad

I used AI to help develop PudgyPad, write the documentation, and create the artwork. I feel a little guilty about the energy and other resources that took.

I spent hours trying to get this working on my own. With kids, a full-time job, spending time with and supporting my amazing wife, and keeping the house somewhat in order, time to play was already hard to come by. More nights than I can count, I’d finally sit down on the couch, spend the whole evening troubleshooting, and go to bed without playing a single game.

All I wanted was to pick up my controller and play on my Linux desktop from the living room couch with as little friction as possible. No keyboard, no futzing with HDMI nonsense - just something that worked.

If you’re another tired adult, especially a parent who just got the kids to bed, I hope this gives you a little relief and some good vibes. If even one of you gets to spend that time playing a game, I think it was worth it.

Take Care of Each Other <3

-Chris (@SHRIVES93) Shriver

---

<p align="center">
  <a href="assets/8bitdo-linux-icon.png"><img src="assets/8bitdo-linux-icon.png" width="96" height="96" alt="The bespectacled penguin in an open gray cardigan and lime Crocs holds a controller"></a>
  <br>
  <a href="assets/8bitdo-linux-icon.png">Profile icon (500 × 500)</a> ·
  <a href="assets/8bitdo-linux-banner.png">Banner</a> ·
  <a href="assets/8bitdo-linux-social.png">Social preview</a>
</p>
