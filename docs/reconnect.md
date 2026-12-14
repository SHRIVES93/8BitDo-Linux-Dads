<a id="refresh-the-tv-with-the-xbox-button"></a>

# Refresh the TV with the Xbox/Guide/Home button

**Wait for the dongle to connect, then tap Xbox/Guide/Home once.** Connection by itself leaves the TV alone. On Plasma Wayland the first standalone tap switches all screens off for two seconds and back on. HDMI audio may briefly cut out. Linux must already be awake. [Hardware wake](wake.md) and [Wake-on-LAN](wake-on-lan.md) are separate.

**Xbox/Guide/Home** is the system button labeled Xbox, Guide, or Home on your controller.

## Turn it on

Open **Home → Set everything up for me**. To change only the trigger, select the gamepad under **Customize → USB & receiver**, set **Refresh TV when** to **First Xbox/Guide/Home tap after connection**, then choose **Apply trigger**. Either method runs one watcher at login, bound to the selected receiver's USB ID and physical USB port. A second receiver with the same USB ID on another port cannot trigger it.

On upgrade, an already running watcher keeps its old behavior until restarted. Run automatic setup again with the controller connected to review and save its exact USB port. Setup keeps an explicit reconnect trigger. A v0.19 or v0.20 service without a trigger uses the Xbox/Guide/Home default the next time it starts. You can change it under **Customize → USB & receiver**.

Older services without `--port` still work when there is only one matching receiver. With several matching receivers attached, they pause and ask you to select a port. Unplugging the extra receiver does not count as an automatic reconnect event. Save the selected port to avoid this ambiguity, including when another receiver has no active controller input.

Use your own ID and port from `button-buddy devices` in place of `2dc8:2031` and `1-11.2`. The first command previews the service, the second applies it and the third checks its status.

```sh
button-buddy reconnect enable --id 2dc8:2031 --port 1-11.2
button-buddy reconnect enable --id 2dc8:2031 --port 1-11.2 --apply
button-buddy reconnect status
```

Omitting `--port` when enabling retains an existing saved connection, or selects the only matching attached receiver for a new setup. Ambiguous or disconnected new targets require an explicit selection and a connected receiver. An existing saved connection can remain configured while disconnected; another receiver on a different port is never adopted automatically.

The saved identity describes a USB connection, not a hardware serial number. Moving the receiver, changing its USB mode or changing the hub path requires selecting it again. An identical receiver plugged into the same saved port is indistinguishable. Recheck the selected connection after changing USB topology.

## Test without changing the display

The command-line option remains `--trigger xbox` for this button on every supported controller.

To try a standalone Xbox/Guide/Home tap, run `button-buddy reconnect watch --id 2dc8:2031 --port 1-11.2 --trigger xbox` with your own USB ID and port. Connect the controller to the dongle, then press and release Xbox/Guide/Home once. The preview prints a detection message without changing your screens. Stop it with Ctrl+C. To save this trigger at login, run `button-buddy reconnect enable --id 2dc8:2031 --port 1-11.2 --trigger xbox --apply`.

Button Buddy reads the selected physical joystick's button map and ignores startup state and button combinations. Each controller gets one successful refresh per connection. The watcher releases the joystick afterward. Starting the watcher with the controller already connected also arms the first tap. Steam can still see the button and may open its overlay. The helper never changes Steam bindings or requests exclusive access.

If the preview reports a missing button or unreadable joystick, check XInput mode and local desktop access to the controller. If Steam is running, compare the preview with Steam closed. Use automatic reconnect refresh or the manual shortcut when the Xbox/Guide/Home button is unavailable.

## Automatic reconnect instead

Under **USB & receiver**, set **Refresh TV when** to **Controller reconnects**, then choose **Apply trigger**, or run the following command. It replaces the button trigger. The receiver must remove its gamepad input when the controller turns off and recreate it on connection.

```sh
button-buddy reconnect enable --id 2dc8:2031 --port 1-11.2 --trigger connect --apply
```

The automatic mode waits for one second of stable input, skips existing devices at startup and uses a ten-second cooldown. [The v0.19.0 field report](hardware-notes.md#packaged-reconnect-test-on-december-13-2026) covers this mode before port scoping was added. Both modes ignore Steam virtual controllers and follow physical gamepad inputs belonging to the saved USB ID and port. Joystick node reuse is checked before the Guide button is read.

## Stop and remove it

Use **USB & receiver → Turn off controller refresh** or run `button-buddy reconnect disable --apply`. Stop the watcher before removing or downgrading Button Buddy. The separate resume listener can still open Big Picture. Leave its display action off to avoid duplicate refreshes.

Saving a scoped receiver updates an enabled login-repair profile to version 2. Current builds still read version 1 profiles and recognize older generated services. Version 1 login repair cannot overwrite a newer scoped watcher with a broader selection. Builds predating port support cannot read the new profile or run its `--port` service: disable controller refresh and login repair with the current build before downgrading, then review and save the setup in the older build. Hardware behavior for port scoping still needs a field test; automated tests use simulated USB devices and services.
