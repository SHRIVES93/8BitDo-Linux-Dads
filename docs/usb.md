<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Wired controllers and 2.4 GHz receivers

Connect a controller with a USB data cable, or plug in its paired receiver and turn the controller on. Select the PC or XInput mode listed in your model's [8BitDo manual](https://support.8bitdo.com/). Switches and startup combinations vary by model.

Run either command as your normal user.

```sh
pudgypad devices
pudgypad devices --json
```

PudgyPad reads Linux sysfs to find gamepad input, known receivers and USB Bluetooth adapters. It never captures button presses during a scan. Receivers can appear while their controllers are off.

If you don't see your receiver, choose **Show all USB devices** in the **Connect** step or run `pudgypad devices --all`. This also lists devices with no confirmed controller support. External hubs appear separately. You can include a hub in a controller’s wake settings.

The app also shows connected Bluetooth controllers from BlueZ. Their [USB wake settings](user-guide.md#choose-usb-wake-for-each-device) belong to the adapter. The terminal commands above list only USB devices.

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
   pudgypad driver 1-11.4
   ```

3. To load the distribution's existing `xpad` module, use the following commands.

   ```sh
   pudgypad driver 1-11.4 --apply
   pudgypad devices
   ```

   Run `pudgypad deps --features usb --apply` if you need `sudo` or `modprobe` from kmod. Loading a kernel module is system-wide. Linux decides which devices to bind. The tool leaves existing bindings, module configuration and USB ID tables alone. If the module is missing, install the module package matching your running kernel through your distribution. A kernel update may require a restart.

4. When you see a gamepad event, use Steam → Settings → Controller to check the buttons. If only your game misses input, review its Steam Input setting. A working gamepad can still lack USB wake support.

The [Linux gamepad specification](https://docs.kernel.org/input/gamepad.html) describes button mapping. The [upstream xpad driver](https://github.com/torvalds/linux/blob/master/drivers/input/joystick/xpad.c) lists USB matches. The driver shipped with your kernel can differ.
