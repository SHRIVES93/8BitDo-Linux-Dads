![Pudgy with his controller beside the PudgyPad logo and its dangling pixel heart](assets/8bitdo-linux-banner.png)

# PudgyPad

**Less tinkering. More gaming.**

## Who is this for?

The kids are asleep. The dishes are done. You’ve got 45 minutes before you fall asleep on the couch. Let’s spend them playing.

PudgyPad helps your Linux gaming PC feel more like a console. Set up your 8BitDo controller once, bring the TV picture back with a tap and have Steam Big Picture waiting when your PC resumes.

**[Get started](#get-started) · [All guides](docs/README.md) · [Customize](docs/customization/README.md) · [Get help](docs/troubleshooting/README.md)**

## Get started

1. [Install PudgyPad](docs/getting-started/install.md) on your Linux gaming PC.
2. Open **PudgyPad** from the applications menu. It runs locally in your browser, without an account. Press **F1** for help.
3. Choose **Set up a controller** and [try it while the PC is awake](docs/user-guide.md#first-setup). You can skip USB wake and Steam.

Automatic TV refresh needs a supported 8BitDo USB receiver and a local Plasma Wayland session. [Using another desktop?](docs/configurations.md#partial-feature-path-for-gnome-cinnamon-and-other-desktops)

## What I have actually tested

This project grew out of my own Linux gaming PC. Here is the setup I used:

| Part | My setup |
| --- | --- |
| Linux desktop | CachyOS with KDE Plasma on Wayland and systemd |
| Graphics | NVIDIA RTX 4090 |
| Verified models | **8BitDo Ultimate 3-mode Wireless Controller Rare 40th Anniversary Edition** and [**8BitDo Pro 3 Bluetooth Gamepad**](docs/controllers/pro3.md) |
| Connection | XInput over a 2.4 GHz USB receiver. See the [recorded USB IDs and connection paths](docs/hardware-notes.md#my-hardware-and-software). |
| TV and audio | 4K HDMI TV/display and soundbar |
| Steam | Native Linux Steam in the signed-in desktop session |

Choose **Verified** in [controller setup](docs/user-guide.md#first-setup) to see the models I’ve used. Each model has one card across its colorways. The [hardware notes](docs/hardware-notes.md) cover input, PC wake, picture and sound separately.

**Using a different setup?** I haven’t personally tested the [other configurations](docs/configurations.md). Automated checks cover parts of installation and setup. It takes a real controller, TV and sound system to check the rest.

## How to get back into a game

Once you’ve set up TV refresh, use your controller’s **Xbox/Guide/Home** button. The pictures show a controller with an Xbox button.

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

TV says **No signal** again? [Open the PudgyPad community layout or map the shortcut manually](docs/user-guide.md#repeat-the-refresh-with-xboxguidehome--x) to repeat the refresh without reconnecting.

![Our frustrated penguin holds Xbox/Guide/Home and taps X. He cheers when the TV shows his Steam Big Picture library again.](assets/8bitdo-linux-xbox-x-comic.png)

Once mapped, hold **Xbox/Guide/Home** and tap **X** while the PC is awake. [See the button diagram](assets/8bitdo-linux-steps.png).

**Apple TV took the screen?** [HDMI Slap](docs/hdmi-cec.md) lets the same shortcut ask the TV to switch to your PC. This optional experiment requires a separate Pulse-Eight USB-CEC adapter and the Python bindings for libCEC. It’s off by default and still needs a hardware test. You can run `pudgypad cec status` before the adapter arrives.

## Configure

**“But I actually like tinkering.”** You’re among friends.

| I want to… | Go here |
| --- | --- |
| Open Big Picture at login or change pointer and sign-in settings | [Optional console setup](docs/user-guide.md#console-setup) |
| Watch Plex with a controller in Big Picture | [Optional Plex HTPC setup](docs/user-guide.md#plex-in-big-picture) |
| Refresh the TV automatically on connection | [Controller triggers](docs/reconnect.md) |
| Pair a different controller or check a driver | [Controllers](docs/controllers/README.md) |
| Try NSO N64 controls in Zelda or Banjo | [Quiver layouts](docs/user-guide.md#quiver-layouts) |
| Change Steam, delay or display preferences | [Settings](docs/customization/settings.md) |
| Use PudgyPad inside Steam Big Picture | [Optional Decky plugin preview](docs/decky.md) |
| Research network wake or a physical remote power button | [Wake-on-LAN starting point](docs/wake-on-lan.md) and [copyable AI prompt](docs/wake-on-lan-ai-prompt.md) |
| Fix a problem or restore an install | [Troubleshooting](docs/troubleshooting/README.md) |

## Roadmap

See the [roadmap](docs/roadmap.md) for planned controller support, TV power control and couch projects. [Check current compatibility](docs/controllers/README.md#extended-family) or [help test your setup](docs/hardware-notes.md#field-reports) before relying on a new hardware combination.

[Installation options](docs/getting-started/install.md) · [Release channels](docs/release-channels.md) · [Changelog](CHANGELOG.md)

## Support and contributions

My goal is to support as many controllers as I can. I’ll personally test the ones I own and others I can get my hands on. If I don’t have your model, your testing can help me add support.

I welcome [controller issues](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md) and [pull requests](CONTRIBUTING.md#send-changes-through-a-pull-request) with [evidence from real hardware](CONTRIBUTING.md#help-confirm-another-configuration). Failures and partial results help too. Mark anything you skipped as untested.

Haven’t tested yet? [Request a setup guide](docs/controllers/README.md#request-a-setup-guide) for your model and connection.

For a whole living-room PC, use the [system report](docs/hardware-notes.md#system-capability-reports) to record Wake-on-LAN, USB power and wake, HDMI-CEC and any changes you needed.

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
