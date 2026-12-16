<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Connect an 8BitDo controller

Using a Nintendo Switch Online pad or an 8BitDo USB Wireless Adapter? [Choose the connection and test wake](user-guide.md#launch-on-controller-wake). Both [USB adapter firmware histories](https://support.8bitdo.com/) cover NES, SNES, Famicom, Super Famicom, N64 and Mega Drive pairing. NSO GameCube pairing with these adapters remains unconfirmed.

Start with the model printed on the controller. A USB receiver can identify itself as a different product. The connection determines which part of Linux handles it.

| Connection | What to use | What it tells you |
| --- | --- | --- |
| USB data cable | `pudgypad devices` | Which driver and input nodes Linux assigned |
| 2.4 GHz receiver | `pudgypad devices` before and after turning on the controller | Whether the receiver changes mode or exposes input when the controller connects |
| Bluetooth | `pudgypad bluetooth scan` | Which devices BlueZ knows about, including cached entries |

## Set the hardware mode

The **Xbox/Guide/Home** label in PudgyPad’s refresh instructions means your controller’s system button. Use the power and pairing controls listed for your model below.

These switch positions come from the manufacturer’s manuals. The [verified setups](pudgy-approved.md#results-so-far) cover XInput over a 2.4 GHz receiver on CachyOS. For the Rare edition, select **Ultimate 3-mode Controller for Xbox** and choose **Rare 40th Anniversary Edition** under **Colorway**.

| Controller | USB cable | 2.4 GHz | Bluetooth |
| --- | --- | --- | --- |
| [Ultimate 3-mode Controller for Xbox, Rare edition](https://download.8bitdo.com/Manual/Controller/Xbox/ultimate-3-mode-Xbox-rare-EN.pdf) | Select USB, connect the cable and press Xbox. | Plug in its receiver, select 2.4G and press Xbox. | Select BT, press Xbox and hold Pair for three seconds. Look for `8BitDo Ultimate 3mode Xbox`. |
| [Pro 3 Bluetooth Gamepad](https://download.8bitdo.com/Manual/Controller/Pro3/8BItDo-Pro-3-Bluetooth-Gamepad-for-EN.pdf) | Select D before plugging in. | Select S/X and press Start with the supplied receiver. [Layouts and Home shortcuts](controllers/pro3.md) | Select D, press Start and hold Pair for three seconds. Look for `8BitDo Pro 3`. |

The Pro 3 manual recommends D for wired and Bluetooth use on SteamOS 3.7.13 and later. The receiver instructions above use its Windows PC mode. Other Linux systems and firmware versions can give different results.

For USB, use a data cable and try a direct motherboard port if you see no device. For the receiver, start with the factory pairing and keep the controller switched to 2.4 GHz. Bluetooth scanning only sees devices using Bluetooth. Check the controller in **Steam → Settings → Controller** and confirm that buttons register before investigating suspend.

## Pair over Bluetooth

Use the [Bluetooth setup guide](user-guide.md#bluetooth-and-missing-tools) for the app. To pair from a terminal, sign in to a desktop session with a Bluetooth pairing agent and enable Bluetooth in desktop settings. The default adapter appears in `bluetoothctl show`.

If the tools are missing, run `pudgypad deps --features bluetooth --apply`. Then follow these steps.

1. Put the controller in Bluetooth pairing mode as described above.
2. Find its name and Bluetooth address.

   ```sh
   pudgypad bluetooth scan --seconds 12
   ```

3. Replace the example address with the one you identified. Check any confirmation request in the desktop’s Bluetooth settings.

   ```sh
   pudgypad bluetooth pair AA:BB:CC:DD:EE:FF
   pudgypad bluetooth list
   ```

4. For later connections, turn on the controller and use its saved pairing.

   ```sh
   pudgypad bluetooth connect AA:BB:CC:DD:EE:FF
   ```

Both actions accept `--trust` to tell BlueZ to remember the selected device as trusted. For example, `pudgypad bluetooth connect AA:BB:CC:DD:EE:FF --trust` can authorize future connections. The helper leaves the trust setting alone by default. A desktop pairing agent may apply its own policy. Use `bluetoothctl untrust AA:BB:CC:DD:EE:FF` to clear trust without deleting a bond.

The helper reuses an existing pairing, never removes a device, and only attempts to connect to the address you specify. To read records programmatically, add `--json` to `bluetooth list` or `bluetooth scan`. Omit addresses and unrelated device names from public issue reports.

## If something goes wrong

- **No adapter or discovery fails.** Check `systemctl status bluetooth.service`, `rfkill list` and `bluetoothctl show`. Check that the default adapter is powered on.
- **A device is missing or stale.** Disconnect the controller from its previous host, wake it and hold Pair again. Scan and select its current address. The scan can list nearby phones, headphones and previously cached entries too.
- **Pairing fails.** Keep the controller close, open desktop Bluetooth settings so its agent can respond, and check `pudgypad bluetooth list` before retrying. If the controller is already paired, try connecting to its saved address.
- **Paired but no input.** Confirm the hardware mode, check the input mapping in Steam and compare with a USB connection. BlueZ’s connected state alone cannot establish whether Linux receives gamepad events.
- **The controller lights up but the PC stays asleep.** See the [hardware notes](hardware-notes.md) for the separate USB wake requirements. A receiver can reconnect while the computer remains suspended.

The Bluetooth commands use [BlueZ discovery](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Adapter.rst) and [Device1 pairing, connection and trust](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst).
