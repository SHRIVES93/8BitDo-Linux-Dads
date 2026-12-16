# Connect a controller

Start with your connection type. A USB receiver can be present even when the controller is off.

- [Pro 3 over 2.4 GHz, layouts and Home shortcuts](pro3.md)
- [USB receivers and drivers](../usb.md)
- [Bluetooth and controller modes](../controllers.md)
- [Compare similar controllers by photo](../../assets/controllers/README.md#compare-similar-controllers)
- [Request a setup guide for another controller](#request-a-setup-guide)
- [Tested configurations and reporting](../hardware-notes.md)
- [Starting configurations for other distributions](../configurations.md)

[Back to PudgyPad](../../README.md)

## Extended Family

These are observations on specific machines. A USB ID can change with the controller mode or receiver firmware. Treat input, display recovery and wake as separate tests.

<!-- BEGIN GENERATED HARDWARE TABLE -->

| USB ID | Device | Reported setup | PC wake | TV refresh |
| --- | --- | --- | --- | --- |
| 2dc8:2031 | 8BitDo XInput gamepad | CachyOS, Plasma, 2.4 GHz, v0.19.0 | Unverified | Automatic reconnect worked. Xbox/Guide/Home tap watcher unverified. |
| 2dc8:3109 | 8BitDo Pro 3 Receiver | CachyOS, Plasma, Genesys hub | No wake reported on this hub | Unverified here. See 2dc8:310b for direct USB. |
| 2dc8:310b | 8BitDo Pro 3 Receiver (active) | CachyOS, Plasma, direct 2.4 GHz, XInput | Resumed with shared hub wake enabled. Source uncertain. | Home restored the picture after reboot. HDMI audio remains inconsistent. |
| 28de:1304 | Steam Controller Puck | CachyOS, Plasma, Terminus hub | Wake reported with hub wake enabled | Unverified |

<!-- END GENERATED HARDWARE TABLE -->

Run `pudgypad hardware list` for the full catalog, or look up one USB ID with `pudgypad hardware list 2dc8:2031`. Unknown IDs remain unverified.

## Request a setup guide

1. [Request controller verification](https://github.com/SHRIVES93/pudgypad/issues/new?template=device-verification.yml) with the printed model and **one** connection. You can start before testing. For an unlisted model, include official product and manual links and a sourced PNG if available.
2. Open [Controller guides](https://github.com/SHRIVES93/pudgypad/actions/workflows/controller-guide.yml) and choose the run with your issue number. Read the guide in **Summary** or download `controller-guide-<number>` under **Artifacts**. Editing or reopening the issue creates a new run. Use the latest one.
3. Test the guide twice and share the results on the issue. A draft stays **unverified** until a maintainer reviews the physical evidence. New links and photos need review before they appear in guides.

Already have results? The [configuration report](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md) also generates a guide when you fill in its controller and connection fields.

## Add your controller

Follow the [two-trial checklist](../hardware-notes.md#field-reports) to create and validate a private report. Review the file before [sharing your results](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md). Nothing uploads automatically.

Maintainers, keep the full observations and any conflicting results in [hardware notes](../hardware-notes.md). The app, CLI and table share a [generated hardware summary](../development/README.md#documentation-owners). Update its source in `src/button_buddy/compatibility.py` and regenerate the table.

## Preview a guide locally

From a source checkout, run `python3 tools/controller_guide.py --report controller-test.json > controller-guide.md` with a completed, validated report. Open the Markdown file to review the setup and a fresh two-trial checklist. The generator reads only local files. Opening the preview may load photos from GitHub.

The [guide template](https://github.com/SHRIVES93/pudgypad/blob/main/tools/templates/controller-guide.md) uses the [standard setup](https://github.com/SHRIVES93/pudgypad/blob/main/tools/templates/controller-setup.md) for new models. Catalog matches include manufacturer links and reviewed photos when available. A maintainer can add a dedicated page under `docs/controllers/` and register its exact catalog ID and connection in `GUIDES` in `tools/controller_guide.py`. The Pro 3 receiver is the first example. Different connections keep separate instructions.
