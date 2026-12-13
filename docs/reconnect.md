# Refresh the TV when the controller connects

Some receivers remove their Linux gamepad input when the controller turns off and recreate it when it reconnects. Button Buddy can detect that return and run the same two-second DPMS refresh used by Xbox + X. The PC must be awake. Hardware wake and [Wake-on-LAN](wake-on-lan.md) are separate.

The CachyOS owner confirmed that both the manual watcher and the packaged v0.19.0 feature restored the TV on reconnect for a Generic X-Box pad with ID `2dc8:2031`. The receiver stayed plugged in while its physical gamepad input disappeared and returned. See the [packaged test record](hardware-notes.md#packaged-reconnect-test-on-december-13-2026) for the confirmed result and outcomes that still need testing.

## Turn it on

On Plasma Wayland, open **USB & receiver**, choose the 8BitDo device and select **Refresh on reconnect**. Read the confirmation before enabling. A separate user service starts at login and watches the selected vendor and product ID.

From a desktop terminal you can preview and then apply the same setup. Use the actual ID from `button-buddy devices`.

```sh
button-buddy reconnect enable --id 2dc8:2031
button-buddy reconnect enable --id 2dc8:2031 --apply
button-buddy reconnect status
```

Turn the controller off, wait a few seconds, then turn it on. Once its gamepad input returns and stays present for a second, all screens should turn off for two seconds and turn back on. The refresh can briefly interrupt HDMI audio.

There is no flash just from enabling the service, signing in or restarting it with a controller already present. A ten-second cooldown suppresses repeated reconnects. Steam's virtual controller is ignored. A receiver that always presents its gamepad input cannot use this trigger. Two physical pads with the same USB ID share this selection.

If you already refresh automatically after resume, choose **After resume → Plasma display action → None** to avoid two separate refresh requests. You can keep the manual Xbox + X binding as a fallback.

## Try it without installing a service

```sh
button-buddy reconnect watch --id 2dc8:2031
button-buddy reconnect watch --id 2dc8:2031 --apply
```

The first command only reports new connections. The second allows display refresh. Press Ctrl+C to stop either command. These commands never send keyboard input to Steam.

## Stop and remove it

```sh
button-buddy reconnect disable --apply
```

Use **Stop reconnect refresh** in the app for the same operation. Disable this optional service before removing or downgrading Button Buddy. It is separate from `resume-display.service`.

Check its log with `journalctl --user -u button-buddy-reconnect.service -b`. Missing or unreadable input information restarts the watcher after a delay. Errors from KScreen are logged and do not stop future connection checks. An inactive desktop session skips the action. Receiver lights alone cannot confirm that Linux has resumed.

## Xbox button after connection

To try a standalone Xbox (Guide) tap, run `button-buddy reconnect watch --id 2dc8:2031 --trigger xbox` with your own USB ID. Connect the controller to the dongle, then press and release Xbox once. The preview prints a detection message without changing your screens. Stop it with Ctrl+C. To save this trigger at login, run `button-buddy reconnect enable --id 2dc8:2031 --trigger xbox --apply`.

Button Buddy reads the selected physical joystick's button map and ignores startup state and button combinations. Each controller gets one successful refresh per connection. The watcher releases the joystick afterward. Starting the watcher with the controller already connected also arms the first tap. Steam can still see the button and may open its overlay. The helper never changes Steam bindings or requests exclusive access.

If the preview reports a missing button or unreadable joystick, check XInput mode and local desktop access to the controller. If Steam is running, compare the preview with Steam closed. Use automatic reconnect refresh or the manual shortcut when the Guide button is unavailable.
