# Refresh the TV with the Xbox button

**Wait for the dongle to connect, then tap Xbox (Guide) once.** Connection by itself leaves the TV alone. On Plasma Wayland the first standalone tap switches all screens off for two seconds and back on. HDMI audio may briefly cut out. Linux must already be awake. [Hardware wake](wake.md) and [Wake-on-LAN](wake-on-lan.md) are separate.

## Turn it on

Open **Home → Set everything up for me**. To change only the trigger, select the gamepad under **Customize → USB & receiver**, set **Refresh TV when** to **First Xbox tap after connection**, then choose **Apply trigger**. Either method runs one watcher at login.

On upgrade, an already running watcher keeps its old behavior until restarted. Run automatic setup again with the controller connected. A v0.19 or v0.20 service without a trigger uses the new default the next time it starts. Setup keeps an explicit reconnect trigger. You can change it under **Customize → USB & receiver**.

Use your own ID from `button-buddy devices` in place of `2dc8:2031`. The first command previews the service, the second applies it and the third checks its status.

```sh
button-buddy reconnect enable --id 2dc8:2031
button-buddy reconnect enable --id 2dc8:2031 --apply
button-buddy reconnect status
```

## Test without changing the display

To try a standalone Xbox (Guide) tap, run `button-buddy reconnect watch --id 2dc8:2031 --trigger xbox` with your own USB ID. Connect the controller to the dongle, then press and release Xbox once. The preview prints a detection message without changing your screens. Stop it with Ctrl+C. To save this trigger at login, run `button-buddy reconnect enable --id 2dc8:2031 --trigger xbox --apply`.

Button Buddy reads the selected physical joystick's button map and ignores startup state and button combinations. Each controller gets one successful refresh per connection. The watcher releases the joystick afterward. Starting the watcher with the controller already connected also arms the first tap. Steam can still see the button and may open its overlay. The helper never changes Steam bindings or requests exclusive access.

If the preview reports a missing button or unreadable joystick, check XInput mode and local desktop access to the controller. If Steam is running, compare the preview with Steam closed. Use automatic reconnect refresh or the manual shortcut when the Guide button is unavailable.

## Automatic reconnect instead

Under **USB & receiver**, set **Refresh TV when** to **Controller reconnects**, then choose **Apply trigger**, or run the following command. It replaces the button trigger. The receiver must remove its gamepad input when the controller turns off and recreate it on connection.

```sh
button-buddy reconnect enable --id 2dc8:2031 --trigger connect --apply
```

The automatic mode waits for one second of stable input, skips existing devices at startup and uses a ten-second cooldown. [The v0.19.0 field report](hardware-notes.md#packaged-reconnect-test-on-december-13-2026) covers this mode. Both modes ignore Steam virtual controllers and apply to all physical pads sharing the selected USB ID.

## Stop and remove it

Use **USB & receiver → Turn off controller refresh** or run `button-buddy reconnect disable --apply`. Stop the watcher before removing or downgrading Button Buddy. The separate resume listener can still open Big Picture. Leave its display action off to avoid duplicate refreshes.
