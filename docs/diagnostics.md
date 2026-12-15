# Check a Linux desktop before changing settings

Open **Help & recovery** to check your desktop, Bluetooth service and Steam installation. Expand **Detailed local diagnostics** for more information. For a terminal report, run this command as your desktop user in the same session as Steam.

```sh
pudgypad doctor
```

The command checks settings, USB devices, tools, systemd services and Steam, including Flatpak. It reads selected motherboard and BIOS fields for the [power-on assessment](power-on.md). It leaves the system unchanged and never scans for nearby devices.

| Result | What to check next |
| --- | --- |
| USB present without gamepad input | Power on the controller and wait for it to connect. Check the receiver mode, then run `pudgypad devices` locally. |
| Wake policy enabled | Test a real suspend and resume separately. A receiver can reconnect while the PC stays asleep. |
| Power-on support documented, unsupported or unknown | Check the [motherboard and BIOS evidence](power-on.md#read-the-result). Test the receiver separately. |
| Desktop other than Plasma Wayland | You can still use USB, Bluetooth and Steam. The TV shortcut needs Plasma 6 Wayland. |
| BlueZ inactive | For Bluetooth pairing, check the system Bluetooth service and enable the radio in desktop settings. |
| Listener inactive | The manual TV shortcut can still work. Enable the listener only if you want automatic resume actions. |
| Existing Steam sleep hook | Check whether it already opens Big Picture. [Avoid duplicate launches](display.md#keep-an-existing-big-picture-hook) before enabling another listener. |
| Optional Decky Loader or plugin unavailable | [Check Decky](#optional-decky-check) if you use it. Other features remain available. |

## Optional Decky check

Choose **Help & recovery → Optional: Decky companion → Check Decky**. The terminal report includes this check automatically. Both read local service and plugin details without installing software, restarting services or requesting administrator access.

[Read the Decky results](decky.md#check-decky-from-the-desktop) and verify the tab and plugin in Steam separately.

## Share a report

```sh
pudgypad doctor --json
```

The JSON report uses schema 1 and includes the app version, distribution, desktop session, tool and service states, and suggested actions. A successful report exits with zero even if some features are unavailable.

| Field | What it means |
| --- | --- |
| `usb` | Vendor and product IDs, ports, input and wake flags. An empty list means no matching devices. `null` means the check could not run. |
| `decky` | Loader and plugin states, plus a sanitized `plugin_version` or `null` if it cannot be verified. |
| `power_on` | Selected motherboard, system and BIOS details, source links and firmware guidance. The check leaves `firmware_settings` at `not_checked` and `receiver` at `unverified`. Unknown models do not block USB wake setup. |

No raw command output, usernames, paths, Bluetooth addresses, serial numbers, USB product names or journal entries are included. Review the report before posting it. Add your controller model, firmware, connection mode and observed behavior separately. The report cannot confirm a successful hardware wake or TV recovery.

## Guided repairs

Use the [missing-tools check](user-guide.md#bluetooth-and-missing-tools) or review **Background helpers & recovery** in the app. After each fix, choose **Run checks again**. Leave any features you intentionally disabled off.

For a blank TV, confirm that the PC is awake. In controller setup, **Test & finish → Test display refresh** asks for confirmation before blanking every display for two seconds. HDMI audio may pause. Opening diagnostics never runs this test.
