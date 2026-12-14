<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Connect an 8BitDo controller

Start with the model printed on the controller. A USB receiver can identify itself as a different product. The connection determines which part of Linux handles it.

| Connection | What to use | What it tells you |
| --- | --- | --- |
| USB data cable | `button-buddy devices` | Which driver and input nodes Linux assigned |
| 2.4 GHz receiver | `button-buddy devices` before and after turning on the controller | Whether the receiver changes mode or exposes input when the controller connects |
| Bluetooth | `button-buddy bluetooth scan` | Which devices BlueZ knows about, including cached entries |

## Set the hardware mode

The **Xbox/Guide/Home** label in Button Buddy’s refresh instructions means your controller’s system button. Power-on and pairing controls are listed separately below; use the controls named for your model.

These switch positions come from the manufacturer’s manuals. The Rare manual documents PC connections for Windows and Bluetooth for Android and Apple devices. Its Linux behavior still needs field reports.

| Controller | USB cable | 2.4 GHz | Bluetooth |
| --- | --- | --- | --- |
| [Ultimate 3-mode Controller for Xbox, Rare edition](https://download.8bitdo.com/Manual/Controller/Xbox/ultimate-3-mode-Xbox-rare-EN.pdf) | Select USB, connect the cable and press Xbox. | Plug in its receiver, select 2.4G and press Xbox. | Select BT, press Xbox and hold Pair for three seconds. Look for `8BitDo Ultimate 3mode Xbox`. |
| [Pro 3 Bluetooth Gamepad](https://download.8bitdo.com/Manual/Controller/Pro3/8BItDo-Pro-3-Bluetooth-Gamepad-for-EN.pdf) | Select D before plugging in. | The PC instructions use S/X, Start and the supplied receiver. | Select D, press Start and hold Pair for three seconds. Look for `8BitDo Pro 3`. |

The Pro 3 manual recommends D for wired and Bluetooth use on SteamOS 3.7.13 and later. The receiver instructions above use its Windows PC mode. Other Linux systems and firmware versions can give different results.

For USB, use a data cable and try a direct motherboard port if you see no device. For the receiver, start with the factory pairing and keep the controller switched to 2.4 GHz. Bluetooth scanning only sees devices using Bluetooth. Check the controller in **Steam → Settings → Controller** and confirm that buttons register before investigating suspend.

## Pair over Bluetooth

Choose **Bluetooth → Check Bluetooth tools** or run `button-buddy deps --features bluetooth --apply` to install missing BlueZ and systemd tools. Use a signed-in desktop session with a Bluetooth pairing agent. Enable Bluetooth in the desktop settings. The helper uses the default adapter shown by `bluetoothctl show`.

1. Put the controller in Bluetooth pairing mode as described above.
2. Find its name and Bluetooth address.

   ```sh
   button-buddy bluetooth scan --seconds 12
   ```

3. Replace the example address with the one you identified. Check any confirmation request in the desktop’s Bluetooth settings.

   ```sh
   button-buddy bluetooth pair AA:BB:CC:DD:EE:FF
   button-buddy bluetooth list
   ```

4. For later connections, turn on the controller and use its saved pairing.

   ```sh
   button-buddy bluetooth connect AA:BB:CC:DD:EE:FF
   ```

Both actions accept `--trust` to tell BlueZ to remember the selected device as trusted. For example, `button-buddy bluetooth connect AA:BB:CC:DD:EE:FF --trust` can authorize future connections. The helper leaves the trust setting alone by default. A desktop pairing agent may apply its own policy. Use `bluetoothctl untrust AA:BB:CC:DD:EE:FF` to clear trust without deleting a bond.

The helper reuses an existing pairing, never removes a device, and only attempts to connect to the address you specify. To read records programmatically, add `--json` to `bluetooth list` or `bluetooth scan`. Omit addresses and unrelated device names from public issue reports.

## If something goes wrong

- **No adapter or discovery fails.** Check `systemctl status bluetooth.service`, `rfkill list` and `bluetoothctl show`. Check that the default adapter is powered on.
- **A device is missing or stale.** Disconnect the controller from its previous host, wake it and hold Pair again. Scan and select its current address. The scan can list nearby phones, headphones and previously cached entries too.
- **Pairing fails.** Keep the controller close, open desktop Bluetooth settings so its agent can respond, and check `bluetooth list` before retrying. A controller with a saved pairing may only need `bluetooth connect`.
- **Paired but no input.** Confirm the hardware mode, check the input mapping in Steam and compare with a USB connection. BlueZ’s connected state alone cannot establish whether Linux receives gamepad events.
- **The controller lights up but the PC stays asleep.** See the [hardware notes](hardware-notes.md) for the separate USB wake requirements. A receiver can reconnect while the computer remains suspended.

The Bluetooth commands use [BlueZ discovery](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Adapter.rst) and [Device1 pairing, connection and trust](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst).
