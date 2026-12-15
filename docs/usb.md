<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Wired controllers and 2.4 GHz receivers

Connect a controller with a USB data cable, or plug in its paired receiver and turn the controller on. Select the PC or XInput mode listed in your model's [8BitDo manual](https://support.8bitdo.com/). Switches and startup combinations vary by model.

Run either command as your normal user.

```sh
button-buddy devices
button-buddy devices --json
```

The scan reads Linux sysfs. It never opens the input events or captures button presses. It identifies devices that expose gamepad input, known controller receivers and USB Bluetooth adapters. A powered receiver can appear even while its controller is off. An unfamiliar receiver without active gamepad input may need the explicit **Show all USB devices** option in the browser app, or `button-buddy devices --all`. Those additional rows are labeled as other USB devices; their presence is not a claim of controller support. External hubs are identified separately and are not offered as standalone wake targets.

The browser’s **Connect** step also lists connected Bluetooth controllers reported by BlueZ. Their USB wake setting, when available, belongs to the USB Bluetooth adapter. The command above is a USB inventory; use the app's Bluetooth controls for pairing. See the [guided wake controls](user-guide.md#choose-usb-wake-for-each-device).

| Field | How to use it |
| --- | --- |
| Port | Use the complete port such as `1-11.4` to select the receiver. Moving it can change this value. |
| ID and name | Compare these with the pad on and off. One receiver may present different IDs by mode. |
| USB drivers | `usbhid` can be normal for a HID interface. `xpad` handles compatible Xbox interfaces. |
| Input events | Linux created these event nodes. A keyboard, mouse or receiver control can have one too. |
| Gamepad events | These nodes advertise the standard Linux gamepad button. Older drivers can use other mappings. |
| Wake | Read from receiver through any hubs to the host. Missing or unsupported flags cannot be enabled here. |
| Saved preference | A separate per-port on/off choice, temporary or persistent. An enabled flag is not evidence of a successful hardware wake. |

On the reference PC the receiver appeared as `2dc8:3109` with a HID interface. A separate observation showed `2dc8:310b` with `xpad` bound. Product strings on that system reported “Pro 3 Receiver”. The tool uses the active interface descriptors because IDs alone cannot tell you the physical model or driver mode.

## When no gamepad appears

1. Run `lsusb` and `lsusb -t` if available. Try a data cable or a direct motherboard port. If using a receiver, check pairing and wake the controller before rescanning.
2. If the scan reports an unbound Xbox interface, preview the driver request using your actual port.

   ```sh
   8bitdo-linux driver 1-11.4
   ```

3. To load the distribution's existing `xpad` module, use the following commands.

   ```sh
   8bitdo-linux driver 1-11.4 --apply
   button-buddy devices
   ```

   Run `button-buddy deps --features usb --apply` if you need `sudo` or `modprobe` from kmod. Loading a kernel module is system-wide. Linux decides which devices to bind. The tool leaves existing bindings, module configuration and USB ID tables alone. If the module is missing, install the module package matching your running kernel through your distribution. A kernel update may require a restart.

4. When you see a gamepad event, use Steam → Settings → Controller to check the buttons. If only your game misses input, review its Steam Input setting. A working gamepad can still lack USB wake support.

The [Linux gamepad specification](https://docs.kernel.org/input/gamepad.html) describes button mapping. The [upstream xpad driver](https://github.com/torvalds/linux/blob/master/drivers/input/joystick/xpad.c) lists USB matches. The driver shipped with your kernel can differ.
