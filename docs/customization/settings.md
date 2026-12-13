# Personalize your setup

## Set up your controller

Run `8bitdo-linux devices` to inspect connected USB hardware. The [USB guide](../../docs/usb.md) covers input events, JSON output and loading the existing xpad driver.

Run `8bitdo-linux bluetooth scan` to find a controller. Follow the [connection guide](../../docs/controllers.md) for the Rare edition and Pro 3, pairing, reconnecting and optional trust.

Use `8bitdo-linux wake PORT --parents` to preview the wake path. Replace `PORT` with a port printed by `devices`. See the [wake guide](../../docs/wake.md) for optional administrator changes and how to undo any saved rules before uninstalling.

See [controller TV refresh](../../docs/reconnect.md) to test the Xbox button, choose automatic refresh or stop the watcher.

## Recover a blank TV

On KDE Plasma Wayland, try `8bitdo-linux display wake` first. If the TV stays blank after Linux wakes, try the two-second refresh from the CachyOS setup. It turns **all screens** off and on with `kscreen-doctor` without requesting a resolution change.

```sh
8bitdo-linux display refresh           # preview only
8bitdo-linux display refresh --apply   # run once
```

For automatic refresh, choose **After resume → Plasma display action → Refresh all screens** and save. All automatic display actions are off by default.

## Desktop app

Open **Button Buddy ’95** in your application menu or run `button-buddy gui`. The [Setup guide](../../docs/setup.md) walks you through pairing, the TV shortcut and Big Picture. You can skip it or reopen it anytime. Select **Home → Advanced → Check compatibility** or run [`button-buddy doctor`](../../docs/diagnostics.md) to check the current desktop, Steam, receiver and sleep hook. Choose **Dependencies → Install missing packages** to repair a setup. You can also run `8bitdo-linux deps --apply` in a terminal. After a minimal home install, run `./install.sh --features gui` in the checkout to add the desktop launcher.

Use **USB & receiver** to inspect drivers and preview wake settings. **Bluetooth** scans and pairs your selected address. **After resume** configures Steam and KDE actions. **Shortcut** sets up the optional Xbox + X fallback. **Service** shows the listener status, enables or disables it and runs the saved actions on demand. Automatic setup can load xpad for a matching unbound interface. Changing USB wake policy requires a separate terminal command.

## Configure

```sh
8bitdo-linux config
8bitdo-linux config RESUME_DELAY=5 STEAM_CLIENT=auto START_STEAM=0
8bitdo-linux resume
```

Settings live at `~/.config/resume-display/config` or under `XDG_CONFIG_HOME`. The listener reads the file at every resume. Use simple `KEY=value` lines. Shell commands are rejected. See the [defaults](../../config/resume-display.conf.example).

- Set `START_STEAM=1` to launch Steam even if closed. The default only requests Big Picture from a running client. Choose `auto`, `native` or `flatpak` for `STEAM_CLIENT`. Set `OPEN_STEAM_BIG_PICTURE=0` to skip Steam entirely.
- Choose a delay from 0 to 60 seconds. The manual `resume` command runs the configured actions immediately.
- **Changing resolution can cause loud HDMI audio noise.** The [CachyOS reference PC](../../docs/hardware-notes.md#hdmidisplay-observations) now uses a DPMS refresh script and the owner reports quiet operation. Earlier mode changes produced a loud soundbar pop even with software mute.
