# Resume Display Helper

Run selected desktop actions after Linux resumes from suspend. The initial target is a living-room Linux PC that should return to Steam Big Picture after wake, with an optional KDE display-mode refresh for setups whose TV does not reacquire the HDMI picture.

The user service listens for systemd-logind's `PrepareForSleep` signal on the system D-Bus. It runs as the logged-in user; installation does not require root.

## Current status

This is an early community-project scaffold based on one working setup: CachyOS, KDE Plasma Wayland, systemd, Steam, an RTX 4090, and a 4K HDMI display. It is not yet a universal display-fix utility. The service behavior and installer need validation across distributions and desktop sessions before a public release.

## What it does

- Can ask an already-running Steam client to enter Big Picture after resume.
- Can optionally cycle the KDE output from a configured temporary mode back to its preferred mode.
- Runs in the user's systemd session and stores settings under `~/.config/resume-display/`.

It does **not** enable USB wake in firmware, make a controller wake-capable, or repair GPU/HDMI/audio firmware. The controller, USB receiver, hub, motherboard firmware, and kernel must wake the computer first.

## Install from a checkout

Requirements: Linux with systemd, a user systemd manager, `dbus-monitor`, and Bash. Steam and `kscreen-doctor` are optional and only needed for their corresponding actions.

```bash
git clone https://github.com/SHRIVES93/resume-display-helper.git
cd resume-display-helper
./install.sh
```

The installer copies the agent and user unit into the current user's home, creates a sample config if none exists, and enables the service. It does not use `sudo`.

Check service status:

```bash
systemctl --user status resume-display.service
journalctl --user -u resume-display.service -f
```

Uninstall while preserving your config:

```bash
./uninstall.sh
```

## Configure

Edit `~/.config/resume-display/config`:

```sh
# Delay actions until the graphical session has had time to resume.
RESUME_DELAY=5

# Open the existing Steam client in Big Picture after resume.
OPEN_STEAM_BIG_PICTURE=1

# Optional KDE mode cycle. Disabled by default because HDMI audio equipment
# may pop, crackle, or produce a loud transient during link renegotiation.
REFRESH_DISPLAY_MODE=0
KSCREEN_OUTPUT=HDMI-A-1
KSCREEN_TEMP_MODE=1920x1080@60
KSCREEN_RETURN_MODE=3840x2160@60
```

The display-mode cycle is experimental and currently KDE-specific. In the reference setup, `kscreen-doctor` could not disable the only connected output, but changing it to 1080p and restoring 4K caused the TV to reacquire the picture. Muting PipeWire did not prevent a loud soundbar transient, so this option is opt-in. Test at low volume or with the soundbar muted; do not assume software mute will suppress HDMI link noise.

To apply configuration changes, restart the user service:

```bash
systemctl --user restart resume-display.service
```

## Troubleshooting

- If `dbus-monitor` is missing, install the distribution package that provides it (for example, `dbus` on Arch-derived systems).
- If Steam is not installed or running in the logged-in desktop session, the Steam action is skipped or may fail. Check the user journal.
- If KDE is not in a Wayland session or `kscreen-doctor` is unavailable, leave `REFRESH_DISPLAY_MODE=0`.
- If the controller does not wake the computer, this service cannot help: it only runs after the computer resumes.
- For controller-specific USB wake setup and limitations, see [hardware notes](docs/hardware-notes.md).
- For the observations that motivated this helper, including what failed, see [session notes](docs/session-notes.md).

## Scope and safety

The service does not need root privileges. It only reacts after logind reports that the machine has resumed. It cannot make the PC wake from a controller if firmware, the USB host controller, hub, receiver, or controller does not support remote wake.

The KDE resolution cycle is off by default. Enabling it can cause HDMI audio equipment to make loud noises even while the desktop audio sink is muted. It also changes the display mode temporarily, which may affect HDR, VRR, color settings, and multi-display layouts. Enable it only after testing your setup and provide your own output and mode values.

This project is an early source-repository scaffold, not yet a validated cross-distro release. The current installer expects a systemd user session and `dbus-monitor`; the optional display action requires KDE's `kscreen-doctor`. See [publishing plan](docs/publishing.md) for the path to package repositories and app stores.

## Support

If this project is useful to you, voluntary donations are welcome through [Venmo](https://account.venmo.com/u/shrives93) or [PayPal](https://paypal.me/SHRIVES93). Donations are optional and do not affect your rights under the MIT License.

## Project status and publishing

The package name, license, maintainer contact, supported distribution matrix, and public repository URL are not finalized. See [publishing plan](docs/publishing.md) before creating marketplace submissions.
