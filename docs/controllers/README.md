# Connect a controller

Start with your connection type. A USB receiver can be present even when the controller is off.

- [USB receivers and drivers](../usb.md)
- [Bluetooth and controller modes](../controllers.md)
- [Tested configurations and reporting](../hardware-notes.md)

[Back to Button Buddy](../../README.md)

## Extended Family

These are observations on specific machines. A USB ID can change with the controller mode or receiver firmware. Treat input, display recovery and wake as separate tests.

| USB ID | Device | Reported setup | PC wake | TV refresh |
| --- | --- | --- | --- | --- |
| 2dc8:2031 | 8BitDo XInput gamepad | CachyOS, Plasma, 2.4 GHz, v0.19.0 | Unverified | Automatic reconnect worked. Xbox-only watcher unverified. |
| 2dc8:3109 | 8BitDo Pro 3 Receiver | CachyOS, Plasma, Genesys hub | No wake reported on this hub | Unverified |
| 28de:1304 | Steam Controller Puck | CachyOS, Plasma, Terminus hub | Wake reported with hub wake enabled | Unverified |

Open **Customize → USB & receiver** and select a device to see its notes. Alternatively run `button-buddy hardware list` or `button-buddy hardware list 2dc8:2031`. Unknown IDs remain unverified.

## Add your controller

Use **Troubleshoot → New test report** to save a private JSON draft and follow the [two-cycle checklist](../hardware-notes.md#field-reports). Validate the completed draft with `button-buddy hardware check controller-test.json`. Review the contents before [sharing the results](https://github.com/SHRIVES93/8BitDo-Linux-Dads/issues/new?template=controller-report.md). Nothing uploads automatically.

Maintainers should review evidence, add the observation to the hardware notes and update the local catalog and this table together. Keep contradictory results and their connection paths in the detailed notes.
