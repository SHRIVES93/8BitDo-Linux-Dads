# Power on after shutdown over USB

In development builds after v0.32.0, PudgyPad checks your motherboard, system model and BIOS against an offline catalog of manufacturer documentation. You can run the check without collecting model numbers or searching for a manual.

Initial coverage is limited to the exact MSI models named in the linked
Z390 and A520/B550/X570 FAQs, Intel NUC 12 Extreme / Pro X models, ASRock
970 Pro3 R2.0 and Dell OptiPlex 5050. Other models can remain unknown. These
entries do not establish support for an entire manufacturer or chipset.

## Read the result

In the browser app, open **Help & recovery → Starting the PC from full shutdown → Read this PC’s motherboard guidance**. From USB wake, **Read power-on guidance** takes you to Help. The native fallback uses **Show power-on guidance** beside the USB wake controls.

Check the detected model and BIOS, manufacturer evidence and any firmware steps. PudgyPad leaves firmware settings unchanged.

| Assessment | Meaning | Next step |
| --- | --- | --- |
| Support documented | The manufacturer documents USB power-on from shutdown for the matched motherboard or system. | Follow the displayed firmware settings, then test your receiver. The app has not verified the current BIOS settings or the receiver's wake signal. |
| Unsupported according to the manufacturer | The manufacturer explicitly excludes USB power-on from shutdown for this matched model. | Continue with the separate [wake from sleep](wake.md) setup, or check [Wake-on-LAN](wake-on-lan.md) support for your PC. |
| Unknown | The available identifiers or documentation do not establish support. | Use the optional test guidance. This result does not mean the motherboard lacks support, and it does not block wake-from-sleep setup. |

The BIOS version is part of the assessment. Version-specific evidence applies
only to the versions the source identifies. A version that looks newer is
not automatically compatible: manufacturers use different version schemes.
When a source does not specify a BIOS version range, the app says so and
reports model documentation rather than claiming verification of that BIOS.

The source links are available for review, but all matching and displayed
steps work offline. Updating PudgyPad brings updated catalog entries.

## Shutdown is separate from sleep

A normal shutdown leaves the PC in ACPI **S5** while a power source can still
provide standby power. Starting from that state is a fresh boot, not resuming
a saved desktop session. An unplugged desktop, or one whose PSU is switched
off, has no ordinary standby-powered USB wake path. A laptop may retain
standby power from its battery; its own hardware and firmware limits apply.
See the
[ACPI definitions of soft off and mechanical off](https://uefi.org/specs/ACPI/6.6/02_Definition_of_Terms.html).

The Linux USB `power/wakeup` flag is a wake policy for a device. An enabled
flag, a powered USB port, a lit receiver or a successful sleep test does not
establish that the same controller can power on the PC from S5. The receiver
must issue a usable wake signal, and the motherboard and USB path must accept
it. See [Linux USB power management](https://docs.kernel.org/driver-api/usb/power-management.html).

PudgyPad and Steam are not running after shutdown. A software controller
shortcut cannot provide the initial power-on. The app therefore keeps
motherboard documentation, firmware settings and the receiver's physical
result separate. Opening the card does not change BIOS settings, flash
firmware, request administrator access or shut down the PC.

## Test the selected receiver

The expanded guidance offers an optional shutdown test when the result is
documented support or unknown. Save your work first and keep the PC's power
button accessible. Use the displayed model-specific settings when available;
the app never guesses a firmware menu for an unidentified model.

1. Keep standby power available. For a desktop, leave it plugged in with its
   PSU switched on. Use the selected receiver and connection path you intend
   to use from the couch.
2. Shut down normally from the desktop and wait until shutdown finishes.
3. Try powering on with that controller alone. A reconnect light or vibration
   does not establish that the PC booted.
4. If it does not boot, use the PC's power button to return. Treat that attempt
   as unsuccessful for this configuration, not proof that every USB device or
   the motherboard is unsupported.

The guidance does not run a shutdown command or save a successful result for
you. Home's **Try suspend** and **Controller wake** questions still test sleep,
not shutdown. Keep those results separate when describing what worked. A
firmware update, changed USB path, different receiver or different firmware
settings warrants another physical test.

## Terminal and diagnostics

The app performs the check automatically. These read-only commands expose
the same assessment for troubleshooting and scripts:

```sh
button-buddy hardware power-on
button-buddy hardware power-on --json
```

`button-buddy doctor` also includes the assessment. Its JSON adds a `power_on`
object without changing the existing diagnostic schema or the companion API
version. A completed check exits successfully even when the result is unknown
or unsupported; that status is data, not a failed system operation.

Only allowlisted system/motherboard vendor, model and revision fields and
BIOS vendor, version and date are read from local DMI files. Missing,
unreadable or placeholder values remain unavailable. The check does not read
serial numbers or UUIDs, invoke `dmidecode`, contact a server or upload a
hardware report. These model and firmware fields are included when you
choose to copy or share diagnostic output, so review it before posting.
Creating an ordinary `hardware new` field-report draft still collects no
machine details automatically.

## Evidence and catalog maintenance

The packaged catalog in `src/button_buddy/power_on_catalog.py` owns the model
matches, source links, BIOS scope, settings and limitations. A model enters
the documented-support or unsupported category only with explicit evidence
for USB wake from **S5**. Evidence about sleep, USB charging or another model
from the same manufacturer is insufficient.

The manufacturer sources include:

- [MSI's Z390 USB wake FAQ](https://us.msi.com/faq/mb-3483), which explicitly
  includes S5 and names the firmware option for its listed models.
- [MSI's S5 USB wake limitation FAQ](https://www.msi.com/faq/8596), which
  explicitly excludes the feature for its listed models. This is not applied
  to every board with the same chipset.
- [Intel's NUC 12 Extreme / Pro X ACPI reference](https://edc.intel.com/content/www/pl/pl/publications/specification-nuc12dcm-nuc12edb/acpi/),
  with [kit and compute-element identifiers](https://edc.intel.com/content/www/us/en/publications/specification-nuc12dcm-nuc12edb/intel-nuc-12-extreme-pro-x-kit-identification-information/)
  and [ASUS's NUC firmware guidance](https://www.asus.com/global/support/faq/1052559/).
- [ASRock's 970 Pro3 R2.0 manual, page 55](https://download.asrock.com/Manual/970%20Pro3%20R2.0.pdf#page=55),
  which documents specific keyboard, mouse and remote wake options. That
  scope does not certify controller receivers.
- Dell OptiPlex 5050 Smart Power On documentation for
  [Micro, page 40](https://dl.dell.com/topicspdf/optiplex-5050-desktop_owners-manual2_en-us.pdf#page=40),
  [Small Form Factor, page 55](https://dl.dell.com/topicspdf/optiplex-5050-desktop_owners-manual_en-us.pdf#page=55)
  and [Tower, page 65](https://dl.dell.com/topicspdf/optiplex-5050-desktop_owners-manual5_en-us.pdf#page=65).
  The feature applies to designated rear USB ports and documents keyboard
  and mouse wake, including their wireless dongles. Controller receivers
  still require a separate test.

Keep matches specific to the documented model and any stated board revision
or BIOS restriction. Do not use a manufacturer, chipset, a partial model
string or the Linux wake flag as a shortcut to a verdict. A missing model or
conflicting evidence stays unknown. Record keyboard-only limitations instead
of promising support for controller receivers.

Matching ignores case and repeated whitespace. For recognized MSI vendors
only, it also removes one terminal board-code suffix in the form
`(MS-7C56)` before comparing the **whole preceding model name**. The original
DMI value remains visible. Model variants such as **MAX**, **WIFI** and
revision labels remain part of the match, and a board code alone never
establishes identity. The format is corroborated by literal DMI model names
in [LibreHardwareMonitor's motherboard identification code](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/blob/master/LibreHardwareMonitorLib/Hardware/Motherboard/Identification.cs);
that code is identification evidence, not evidence of S5 support.

If your model is missing, you can share the local check's output in a
[hardware report](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md).
Maintainers can use those identifiers to research a catalog entry; a user
does not need to find a manual before continuing setup. Physical observations
must identify the controller, firmware and USB path and must remain separate
from manufacturer documentation. Never promote a passing software test to
confirmed hardware support.

[Wake from sleep](wake.md) · [Diagnostics](diagnostics.md) · [User guide](user-guide.md)
