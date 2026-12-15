# Connect a controller

Start with your connection type. A USB receiver can be present even when the controller is off.

- [USB receivers and drivers](../usb.md)
- [Bluetooth and controller modes](../controllers.md)
- [Tested configurations and reporting](../hardware-notes.md)
- [Starting configurations for other distributions](../configurations.md)

[Back to PudgyPad](../../README.md)

## Extended Family

These are observations on specific machines. A USB ID can change with the controller mode or receiver firmware. Treat input, display recovery and wake as separate tests.

<!-- BEGIN GENERATED HARDWARE TABLE -->

| USB ID | Device | Reported setup | PC wake | TV refresh |
| --- | --- | --- | --- | --- |
| 2dc8:2031 | 8BitDo XInput gamepad | CachyOS, Plasma, 2.4 GHz, v0.19.0 | Unverified | Automatic reconnect worked. Xbox/Guide/Home tap watcher unverified. |
| 2dc8:3109 | 8BitDo Pro 3 Receiver | CachyOS, Plasma, Genesys hub | No wake reported on this hub | Unverified |
| 28de:1304 | Steam Controller Puck | CachyOS, Plasma, Terminus hub | Wake reported with hub wake enabled | Unverified |

<!-- END GENERATED HARDWARE TABLE -->

Run `pudgypad hardware list` for the full catalog, or look up one USB ID with `pudgypad hardware list 2dc8:2031`. Unknown IDs remain unverified.

## Add your controller

Follow the [two-trial checklist](../hardware-notes.md#field-reports) to create and validate a private report. Review the file before [sharing your results](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md). Nothing uploads automatically.

Maintainers, keep the full observations and any conflicting results in [hardware notes](../hardware-notes.md). The app, CLI and table share a [generated hardware summary](../development/README.md#documentation-owners). Update its source in `src/button_buddy/compatibility.py` and regenerate the table.
