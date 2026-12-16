# Refresh the TV with the Xbox/Guide/Home button

With the default TV trigger enabled, wait for the controller to connect and tap **Xbox/Guide/Home** alone. Use the system button on your model. On Plasma Wayland, all displays go dark for two seconds and HDMI audio may pause. Linux must already be awake. For a sleeping PC, see [USB wake](wake.md) or [Wake-on-LAN](wake-on-lan.md).

For a pad without Home, use [Automatically launch on controller wake](user-guide.md#launch-on-controller-wake). The automatic reconnect trigger for the same USB receiver then defers to the resume helper. Keep that helper enabled while using this option.

## Turn it on

Follow [first setup](user-guide.md#first-setup) or [choose the trigger manually](user-guide.md#tv-controls). One background service watches the selected receiver’s USB ID and port. A receiver with the same ID on a different port cannot trigger it.

Use your own ID and port from `pudgypad devices` in place of `2dc8:2031` and `1-11.2`. The first command previews the service, the second applies it and the third checks its status.

```sh
pudgypad reconnect enable --id 2dc8:2031 --port 1-11.2
pudgypad reconnect enable --id 2dc8:2031 --port 1-11.2 --apply
pudgypad reconnect status
```

Without `--port`, PudgyPad keeps the saved port for that ID or selects the only matching receiver. Connect the receiver for first setup. With several matches, specify the port explicitly.

The USB ID and port identify a connection. Swapping identical receivers in the same port can look like the same device. Select the receiver again if you move it, change its USB mode or change the hub path. A disconnected receiver keeps its saved port.

## Test without changing the display

If the TV watcher is running, [stop it](#stop-and-remove-it) first so it cannot trigger a refresh during the test. Run the preview with your USB ID and port. The `xbox` option means the system button on any supported controller.

```sh
pudgypad reconnect watch --id 2dc8:2031 --port 1-11.2 --trigger xbox
```

Connect the controller, then press and release **Xbox/Guide/Home** alone. Look for a detection message and stop the preview with **Ctrl+C**. The preview leaves the displays alone. To enable the tap trigger again, use the [setup command](#turn-it-on).

PudgyPad reads the selected physical joystick's button map and ignores startup state and button combinations. Each controller gets one successful refresh per connection. The watcher releases the joystick afterward. Starting the watcher with the controller already connected also arms the first tap. Steam can still see the button and may open its overlay. The helper never changes Steam bindings or requests exclusive access.

If the preview reports a missing button or unreadable joystick, check XInput mode and local desktop access to the controller. If Steam is running, compare the preview with Steam closed. Use automatic reconnect refresh or the manual shortcut when the Xbox/Guide/Home button is unavailable.

## Automatic reconnect instead

To refresh without a button press, select **When the controller connects** in the [TV controls](user-guide.md#tv-controls) or run the command below. This replaces the tap trigger. The receiver must remove its gamepad input when the controller turns off and recreate it on connection.

```sh
pudgypad reconnect enable --id 2dc8:2031 --port 1-11.2 --trigger connect --apply
```

Automatic refresh waits for one second of stable input, skips devices present at startup and uses a ten-second cooldown. Both triggers ignore Steam virtual controllers. PudgyPad checks the physical joystick identity before reading the system button.

The [recorded reconnect result](hardware-notes.md#compatibility-matrix) covers one setup. Selecting between identical receivers by port still needs a hardware test.

## Stop and remove it

Choose **Settings → Background helpers & recovery → Stop shortcut** or run `pudgypad reconnect disable --apply`. This removes the watcher while keeping the controller label and USB wake settings. Stop it before uninstalling PudgyPad.

The [resume helper](customization/settings.md#resume-actions) can still open Big Picture. Keep its display actions off if the controller handles TV refresh.
