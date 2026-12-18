# 8BitDo Pro 3 over 2.4 GHz

Use the [8BitDo Pro 3 Bluetooth Gamepad](https://www.8bitdo.com/pro3/) with its own **2.4 GHz USB receiver**. Bluetooth is part of the model name. Choose the Pro 3 card and select your **Colorway**. The photo shows the orange version.

![Orange Pro 3 on its dock, as shown in the controller picker](../../assets/controllers/pro-3.png)

For the [tested CachyOS setup](../hardware-notes.md#pro-3-direct-usb-test), plug the 2.4 GHz receiver directly into a USB data port on the case or motherboard and leave the dock powered for charging. Use the browser app on the local KDE Plasma Wayland desktop with systemd and KScreen. XInput and the optional shared hub setting survived a reboot. Tapping ♥ restored the picture after reconnecting. The exact wake source and reliable HDMI audio remain open.

## Connect and choose the layout

1. Plug in the receiver and lift the controller off its dock. On the [back of the Pro 3](https://shop.8bitdo.com/cdn/shop/files/3_c6887bb9-9ab9-4cbd-91da-2dc79ff58b73.jpg?v=1760433854&width=1946), slide the switch below the three gold contacts all the way right to **S/X**. Leave it there for either layout. Press **Start** and wait for a steady light. The [8BitDo manual](https://download.8bitdo.com/Manual/Controller/Pro3/8BItDo-Pro-3-Bluetooth-Gamepad-for-EN.pdf) shows the controls and adapter compartment.
2. In the app, select **Pro 3 Bluetooth Gamepad**, name it and choose **Save & connect**. At **Connect**, choose **Look again**. Select the **8BitDo Pro 3 Receiver** that shows controller input. If two look alike, unplug just that receiver, scan, reconnect and scan again.
3. If prompted, choose **Review input tools**, check the [Python evdev package](../dependencies.md) and choose **Install tools**. Approve the request on your local desktop. Look for the two layout choices or [check the message beside the receiver](#if-the-layout-is-unavailable).
4. Close any game. Choose **Nintendo Switch Pro** or **XInput**, review the USB port, layout and sleep shortcut, then choose **Apply layout**. This starts the helper immediately and enables it at desktop login. Check for **Active**. You can also skip this choice and keep the original input.
5. Choose **Use this connection**. Review [USB wake](../wake.md) separately, including any listed external hub. Continue to **TV & Steam**. With a Pro 3 layout active you can skip the optional Steam shortcut. The helper handles the chords directly and keeps the existing controller's watcher.

| Layout | Bottom | Right | Left | Top |
| --- | --- | --- | --- | --- |
| Nintendo Switch Pro | B | A | Y | X |
| XInput | A | B | X | Y |

Follow the positions in the table if the physical caps differ. Both options create an Xbox-compatible virtual gamepad called **PudgyPad Pro 3**. This changes button positions for Linux games and Steam. It leaves the receiver firmware, Steam settings and other controllers alone. The virtual gamepad has no rumble, gyro or extra paddle mappings. A game may still show Xbox prompts.

### Check the buttons without running shortcuts

Close games and keep the pad connected. With the layout **Active**, choose **Review button test → Start 20-second test** in **Connect**. Keep all buttons released until **Ready** appears. While it says **Ready**, try each of these once.

1. Tap ♥ by itself.
2. Hold ♥ and tap X within three seconds. Release both buttons.
3. Hold ♥ and tap B within three seconds. Release both buttons.

Use the positions shown on screen. PudgyPad reports which presses reached this layout and pauses its shortcuts during the test. Other apps may still see the original controller. **Stop immediately** if the prompt changes or the pad disconnects. Outside the test, ♥ + B can suspend the PC. A detected press alone cannot confirm sleep, TV recovery or Steam input.

## Check receiver wake without moving the layout

1. In **Connect**, select the named Pro 3 receiver. **Receiver wake** shows its USB port, current ID, gamepad input and any shared root hub. You can check a different port before choosing **Use this connection**.
2. Leave the receiver plugged in. Put the controller on its powered dock, wait ten seconds and choose **Check receiver wake**. Repeat when the pad is on. If the ID changes, select the matching card again. The idle ID can have different settings. Only save the active connection with gamepad input.
3. If Linux reports a disabled switch with no existing policy, choose **Review receiver-only test** and check the port and ID. **Apply wake settings** enables that switch temporarily. It leaves hubs and saved connections alone. Use **Review receiver restore** on the tested ID afterward. If the ID changed, return the controller to the tested state first.
4. If you see **Try a direct USB port**, Linux found a hub and no receiver wake switch. [Turn off the old layout](#turn-off-a-layout) first. Remove the dongle from the charging dock if it’s inside. Plug it into a USB data port on the PC case or motherboard. The dock can stay powered for charging.
5. Choose **Look again** in **Connect** and select the active receiver. Look for **Direct USB connection**. Even a built-in USB-C port can go through a hub. Apply your layout to the new active port and choose **Use this connection** to restore Home shortcuts.
6. If the direct receiver still has no switch, look for **Shared hub wake** in **Connect** or **USB wake**. [Review the shared setting](../wake.md#shared-hub-wake-for-the-pro-3) or choose **Skip USB wake**. Other devices on this hub could wake the PC too. One PC woke during a [temporary shared hub test](../hardware-notes.md#pro-3-direct-usb-test).

### Test sleep with the controller docked

1. Save your work and keep a keyboard or power button handy. With the active connection saved, open **Test & finish**. Before each [wake test](../user-guide.md#test-wireless-controller-wake), dock the pad for ten seconds and check that its player lights go out. Leave the dongle plugged into the PC.
2. Choose **Test sleep & wake**. Check the idle receiver ID (`2dc8:3109`) and port before confirming. Your layout stays on `2dc8:310b`. If the receiver changes while you review it, check the port again.
3. Wait until the PC has been asleep for 20 seconds. Lift the pad and press Start if needed. Check the PC lights or fans before touching another device. If the PC stays asleep, use your fallback.
4. Once the PC is awake and the light is steady, give XInput a few seconds to reconnect. Tap **♥** to refresh the TV. Record your observations when the active receiver returns. If you can’t tell what woke the PC, leave wake unconfirmed and record picture and audio separately.

## Test before relying on it

![Gray Pro 3 from the top, front and bottom. The Home button is below the face buttons, beside the right stick.](../../assets/guides/pro3-views.png)

Use **Home (♥)** as Guide. Look just to the right of the right stick. **Start** powers on the controller, and the star button sits beside the left stick.

1. With Linux awake, open Steam's controller test. Verify each face button once, both sticks, the D-pad and triggers. Avoid a second Nintendo layout swap in Steam. If Steam also sees the original through raw HID, check which controller responds. Turn off the layout if one press produces two inputs.
2. Wait for the connection. The **first solo Home (♥)** tap refreshes all screens once. Hold **Home** first and tap **X** within three seconds for a repeatable refresh and Big Picture request. Each refresh darkens all screens for about two seconds and can pause HDMI audio. With [HDMI Slap](../hdmi-cec.md) enabled, **♥ + X** requests the PC’s TV input and Big Picture. The solo tap and Steam launch preferences stay the same.
3. Save your work and keep a keyboard or the power button handy. Hold **Home** and tap **B** within three seconds to suspend immediately. This tests the sleep shortcut and can leave the pad on. Wake the PC with your fallback. Run the [docked wake test](#test-sleep-with-the-controller-docked) separately and check whether Big Picture opens automatically. Once Linux is awake, try **Home + X** and record that manual request separately.
4. Dock and undock, then reboot and sign in. Use the same USB port. Check the saved layout under **Connect** and repeat the Steam test. Record input, shortcut, wake, picture and audio separately under **Test & finish**. Follow the [controller reporting steps](./README.md#add-your-controller) to share results.

## If the layout is unavailable

- **Input tools are still missing.** Wait for any pending installation to finish. If desktop approval failed, run `pudgypad deps --features pro3 --apply` as your regular user in a terminal. Review the package list and approve the install. Choose **Check again** to check the receiver without installing anything.
- **The PC shows the sign-in screen.** A [Remote Desktop session](../troubleshooting/README.md#using-the-browser-app-through-remote-desktop) can show PudgyPad while Linux gives the sign-in screen controller access. At the PC, unlock your existing desktop and choose **Check again**.
- **PudgyPad cannot read the gamepad.** From the active desktop, reconnect the receiver, choose **Look again** and select it. The input number can change. Run `pudgypad devices` to find the current **Gamepad events** path.
- **Access denied to `/dev/uinput`.** This device creates the virtual gamepad. Check your distribution’s Steam device rules from the active desktop. Keep PudgyPad running as your regular user.
- **The controller won’t connect.** Check that you’re using its own adapter. Each adapter supports one controller at a time. See the [8BitDo Pro 3 FAQ](https://support.8bitdo.com/faq/pro3.html).
- **Only Nintendo Switch Pro appears.** Fully exit Steam, reconnect the receiver in S/X, power on the pad, then choose **Look again** before reopening Steam. The helper requires the named 8BitDo receiver and one Linux gamepad. It cannot safely identify a generic Nintendo USB device. A Steam name alone cannot determine the Linux driver.
- **The receiver ID changed.** The [Pro 3 device report](https://github.com/libsdl-org/SDL/issues/14252) shows `2dc8:3109` while docked and `2dc8:310b` while active. Other products can share those IDs. The helper waits for the approved port, ID, product and gamepad to return. An active-ID wake rule does not cover a different idle ID. Record both IDs if wake fails.
- **No saved connection.** If you left after **Apply layout**, reconnect the receiver to its original port and select it again.

## Turn off a layout

Before moving the receiver, removing its label or uninstalling PudgyPad, open the Pro 3 card and choose **Connect → Turn off layout**. If you saved the connection with **Use this connection**, you can do this with the receiver unplugged. The original input returns. Restore [shared hub wake](../wake.md#shared-hub-wake-for-the-pro-3) and any [receiver policy](../wake.md#remove-a-plan) separately.

For terminal recovery, substitute the port and ID from your layout review in `pudgypad pro3 disable --port 1-11.4 --id 2dc8:310b --apply`.
