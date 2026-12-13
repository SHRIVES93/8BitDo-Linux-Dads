# Check a Linux desktop before changing settings

Run the check as your desktop user in the same graphical session where you use Steam.

```sh
button-buddy doctor
```

The command reads local settings, USB sysfs, tool availability and systemd unit properties. When Flatpak is installed, it looks up the local Steam app. It never opens Steam, changes displays, starts services, installs software, scans for nearby devices or writes configuration.

| Result | What to check next |
| --- | --- |
| USB present without gamepad input | Power on the controller and wait for it to connect. Check the receiver mode, then run `button-buddy devices` locally. |
| Wake policy enabled | Test a real suspend and resume separately. A receiver can reconnect while the PC stays asleep. |
| Desktop other than Plasma Wayland | You can still use USB, Bluetooth and Steam. The TV shortcut wizard needs Plasma 6 Wayland. |
| BlueZ inactive | For Bluetooth pairing, check the system Bluetooth service and enable the radio in desktop settings. |
| Listener inactive | The manual TV shortcut can still work. Enable the listener only if you want automatic resume actions. |
| Existing Steam sleep hook | Check whether it already opens Big Picture. [Avoid duplicate launches](display.md#keep-an-existing-big-picture-hook) before enabling another listener. |
| Optional Decky Loader or plugin unavailable | Open **Dependencies → Optional: Steam Big Picture / Decky** for the local status and installation or recovery links. Desktop features remain available. |

## Optional Decky check

In the unreleased source preview, `button-buddy doctor` and **Troubleshoot** also report Decky Loader and the Button Buddy plugin. Loader states distinguish **running**, **inactive**, **failed**, **missing** and **unknown**. Plugin states distinguish **installed**, **missing**, **incomplete** and **unknown**. A readable plugin version is included when available.

**Unknown** means the check could not verify a service, installation location or file; it does not mean Decky needs reinstalling. **Running** confirms service activity, and **installed** confirms the expected local plugin files. Verify the Decky tab and enabled Button Buddy panel in Steam separately. These results do not establish host compatibility, controller support or successful TV recovery.

The optional check uses local information and does not change the core dependency result, install software, restart services or ask for administrator access. See the [Decky guide](decky.md#check-decky-from-the-desktop) for supported layouts and next steps.

## Share a report

```sh
button-buddy doctor --json
```

Both formats use the same local checks. The JSON report includes a schema number, app version, known Linux distribution and session labels, tool and service states, USB vendor/product IDs, input and wake flags, and suggested actions. In the source preview, a `decky` object includes the optional Loader and plugin states plus a sanitized `plugin_version`, or `null` when the version cannot be verified. A successful report exits with zero even when some features are unavailable. An empty USB list means no matching device was found. A null USB result means the check could not run.

No raw command output, usernames, paths, Bluetooth addresses, serial numbers, USB product names or journal entries are included. Review the report before posting it. Add your controller model, firmware, connection mode and observed behavior separately. The report cannot confirm a successful hardware wake or TV recovery.

## Guided repairs

Open **Troubleshoot** to check local controller input, the TV watcher and the separate Steam listener. The first two suggested actions take you to the relevant settings or a package review. Check again after each fix. An intentionally disabled feature can stay disabled.

**Test TV refresh** is separate. It asks permission before blanking all screens for two seconds. No test runs when you open the page. If your controller vibrates but nothing changes on screen, verify that the PC is awake before testing the display.
