# 8BitDo Pro 3 over 2.4 GHz

Use the [8BitDo Pro 3 Bluetooth Gamepad](https://www.8bitdo.com/pro3/) with its own **2.4 GHz USB receiver**. Bluetooth is part of the model name. In the app, pick the orange Pro 3 photo even if yours is a different color. The Ultimate 3-mode Rare edition has a separate entry.

![Orange Pro 3 on its dock, as shown in the controller picker](../../assets/controllers/pro-3.png)

This setup is experimental. Use the current browser app from a local KDE Plasma Wayland session with systemd and KScreen. Physical input, sleep, wake, reboot and TV behavior still need a Pro 3 test.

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

## Test before relying on it

![Gray Pro 3 from the top, front and bottom. The Home button is below the face buttons, beside the right stick.](../../assets/guides/pro3-views.png)

Use **Home (♥)** as Guide. Look just to the right of the right stick. **Start** powers on the controller, and the star button sits beside the left stick.

1. With Linux awake, open Steam's controller test. Verify each face button once, both sticks, the D-pad and triggers. Avoid a second Nintendo layout swap in Steam. If Steam also sees the original through raw HID, check which controller responds. Turn off the layout if one press produces two inputs.
2. Wait for the connection. The **first solo Home (♥)** tap refreshes all screens once. Hold **Home** first and tap **X** within three seconds for a repeatable refresh and Big Picture request. All screens go dark for about two seconds. HDMI audio can pause. Steam launch preferences still apply.
3. Save your work and keep a keyboard or the power button handy. Hold **Home** and tap **B** within three seconds to suspend immediately. Reconnect the controller and wait for a steady light. Check whether Linux wakes and Big Picture opens automatically. The helper can refresh the TV only after Linux wakes. If the PC stays asleep, wake it another way. Once Linux is awake, try **Home + X** and record that manual request separately.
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

Before moving the receiver, removing its label or uninstalling PudgyPad, open the Pro 3 card and choose **Connect → Turn off layout**. If you saved the connection with **Use this connection**, you can do this with the receiver unplugged. The original input returns. USB wake has a [separate restore action](../wake.md#remove-a-plan).

For terminal recovery, substitute the port and ID from your layout review in `pudgypad pro3 disable --port 1-11.4 --id 2dc8:310b --apply`.
