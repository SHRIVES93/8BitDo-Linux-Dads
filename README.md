![Our penguin dad in glasses, tube socks and lime Crocs with his controller and a neon pixel heart](assets/8bitdo-linux-banner.png)

# Button Buddy ’95

**Less tinkering. More gaming.** An 8BitDo Linux Dads production.

## Who is this for?

The kids are asleep. The dishes are done. You’ve got 45 minutes before you fall asleep on the couch. Let’s spend them playing.

Button Buddy ’95 helps your Linux gaming PC feel more like a console. Set up your 8BitDo controller once, bring the TV picture back with a tap and have Steam Big Picture waiting when your PC resumes.

**[Download the preview](https://github.com/SHRIVES93/8BitDo-Linux-Dads/releases) · [Automatic setup](docs/quick-setup.md) · [Illustrated user guide](docs/user-guide.md) · [Customize](docs/customization/README.md) · [Get help](docs/troubleshooting/README.md)**

## Download a preview

The easiest setup uses **KDE Plasma on Wayland, a 2.4 GHz 8BitDo receiver and a controller in XInput mode**. For Bluetooth, start with the [pairing guide](docs/controllers.md). Check [hardware reports](docs/hardware-notes.md) for what’s been tested.

1. **Install** the [package for your distribution](docs/getting-started/install.md) or use the [x86-64 Setup AppImage](docs/appimage.md).
2. **Connect** the receiver, turn on your controller and open Button Buddy ’95.
3. On **Home**, review the changes and choose **Set everything up for me**. It checks your controller, desktop, display tools and Steam. Approve any missing packages when Linux asks.

Setup verifies your login services and saves a [repair copy](docs/customization/settings.md#repair-settings-at-login). At desktop login Button Buddy checks for changes after updates, even with your controller off. Already set up? Choose **Customize → Service → Save for login** once after upgrading.

Need a hand? Choose **User guide** or press **F1** anywhere in the desktop app. Help works offline. Press **Esc** to return to your setup.

Steam is optional. Leave it running for Big Picture on resume unless you enable starting it when closed.

## How to get back into a game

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

## Before you put the PC to sleep

Try the Xbox tap with Linux awake first. Waking a sleeping PC also depends on your firmware, USB port and receiver. [Check USB wake or set up a Home Assistant wake button](docs/power/README.md).

## Set up Xbox + X

TV says **No signal** again? This optional [Steam Input shortcut](docs/display.md#map-a-controller-shortcut) lets you repeat the refresh without reconnecting.

![Our frustrated penguin holds Xbox and taps the blue X. He cheers when the TV shows his Steam Big Picture library again.](assets/8bitdo-linux-xbox-x-comic.png)

Hold **Xbox** and tap the **blue X**. This brings an already open Big Picture session back into view. [See the button diagram](assets/8bitdo-linux-steps.png).

## Configure

**“But I actually like tinkering.”** You’re among friends.

| I want to… | Go here |
| --- | --- |
| Refresh the TV automatically on connection | [Controller triggers](docs/reconnect.md) |
| Pair a different controller or check a driver | [Controllers](docs/controllers/README.md) |
| Change Steam, delay or display preferences | [Settings](docs/customization/settings.md) |
| Use Button Buddy inside Steam Big Picture | [Optional Decky plugin preview](docs/decky.md) |
| Fix a problem or restore an install | [Troubleshooting](docs/troubleshooting/README.md) |

## Roadmap

Planned for the couch crew

- [More 2.4 GHz 8BitDo controllers](docs/roadmap.md#more-24-ghz-8bitdo-controllers) in automatic setup.
- [8BitDo Bluetooth adapters](docs/roadmap.md#8bitdo-bluetooth-adapters) with the same one-tap TV refresh as 2.4 GHz receivers where supported.
- [HDMI-CEC](docs/roadmap.md#hdmi-cec-for-tv-power-and-input-selection) for optional TV power and input switching once Linux is awake.
- **[HDMI Slap](docs/roadmap.md#hdmi-slap)** to take the TV back from Apple TV with **Xbox + X**.
- [Nintendo Switch Online controllers](docs/roadmap.md#nintendo-switch-online-controllers) with model-specific shortcuts.
- [One PC and two rooms](docs/roadmap.md#one-pc-and-two-rooms), an illustrated guide to our basement gaming setup.
- [A printable Wake-on-LAN button](docs/roadmap.md#a-printable-wake-on-lan-button) to wake the basement PC from the couch.

[See the roadmap and help test your setup](docs/roadmap.md) · [Check current compatibility](docs/controllers/README.md#extended-family)

## Install from a checkout

[Source installation, upgrades and removal](docs/getting-started/install.md#install-from-a-checkout) · [All guides](docs/README.md) · [Changelog](CHANGELOG.md)

## Support and contributions

[Share a controller test](docs/hardware-notes.md#field-reports) or [help build Button Buddy](docs/development/README.md). We’re independent fans, unaffiliated with 8BitDo, Valve or the Linux Foundation. [MIT license](LICENSE).

If this project is useful to you, voluntary donations are welcome through [Venmo](https://account.venmo.com/u/shrives93) or [PayPal](https://paypal.me/SHRIVES93). Donations are optional and do not affect your rights under the MIT License.

## Please consider donating to the following locations

![Penguin dad sets up, tweaks his TV, checks the USB receiver, naps, refuels with coffee and plays with his kids.](assets/mascot/dad.png)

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
