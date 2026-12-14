<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# My tested setup and recorded results

I built Button Buddy around my own Linux gaming PC. This page records the hardware I used and the individual results I reported. It does not establish that every feature in the current preview has been physically tested. For other distributions, use the [adjacent configurations and their testing limits](configurations.md).

## My hardware and software

| Part | Recorded setup |
| --- | --- |
| PC and graphics | Desktop PC with NVIDIA RTX 4090 |
| Distribution and session | CachyOS, KDE Plasma on Wayland, systemd |
| Display and audio | 4K HDMI TV/display and soundbar chain |
| Steam | Native Linux Steam running in the logged-in desktop session; the original login entry used `/usr/bin/steam` |
| Personal controller | **8BitDo Ultimate 3-mode Wireless Controller Rare 40th Anniversary Edition**, confirmed by the owner on December 13, 2026; 2.4 GHz USB receiver and XInput mode |
| Packaged reconnect test | Gamepad input `2dc8:2031`, named **Generic X-Box pad** by Linux, with Button Buddy **v0.19.0** |
| Other recorded USB paths | **8BitDo Pro 3 Receiver** `2dc8:3109` through a Genesys Logic hub and directly to the motherboard; **Steam Controller Puck** `28de:1304` through a Terminus hub |

The owner clarified the controller's full model name above. The original notes shortened it to Ultimate 3, while one USB device was labeled Pro 3 Receiver. Keep the physical controller name and Linux device labels distinct: this clarification does not establish a new mapping between the reported USB IDs. The observations below keep each USB ID and connection path separate.

Exact motherboard, TV, soundbar and HDMI cable models, cable length, controller/receiver firmware, kernel, graphics driver and desktop versions were not recorded in these reports. These are unknowns to fill in, not hardware requirements. The PC-to-TV layout is described in the [living room setup](roadmap.md#one-pc-and-two-rooms).

## Compatibility matrix

These are observations from the CachyOS/Plasma desktop above. The first rows describe the original setup. The final row records the packaged v0.19.0 reconnect test. A successful result applies only to the listed behavior, version and path.

| Device and connection | Receiver or input | PC wake from suspend | TV refresh and sound |
| --- | --- | --- | --- |
| Steam Controller Puck `28de:1304` through a Terminus hub | Puck detected | Woke the PC after enabling wake on the hub | Unverified |
| 8BitDo Pro 3 receiver `2dc8:3109` through a Genesys hub | Receiver detected | No wake reported after enabling the parent hub | Unverified for this path |
| 8BitDo receiver connected directly to the motherboard | Owner reported a steady light and vibration | No wake reported | Unverified for this path |
| Steam Input Xbox + X after the PC wakes | Controller shortcut reached Plasma | Already awake | Personal DPMS script restored the picture without the earlier soundbar pop |
| Bluetooth or wired 8BitDo controller | Unverified | Unverified | Unverified |
| Button Buddy v0.19.0, 8BitDo 2.4 GHz gamepad input `2dc8:2031` | Input disappeared when the controller turned off and returned on reconnect | Not established by this test | Owner confirmed automatic reconnect TV refresh worked after package installation. Audio was not separately reported. |

A receiver light confirms only a connection indicator. A blank TV can also hide an awake PC. The historical reports lack paired timestamps for the button and resume events. Use the [field checklist](#field-reports) to test your setup.

## Packaged reconnect test on December 13, 2026

After the manual watcher succeeded, the owner installed the v0.19.0 CachyOS package and received the command `button-buddy reconnect enable --id 2dc8:2031 --apply`. The owner then confirmed that it worked. This records a successful packaged installation and reconnect TV refresh on the reference desktop.

The Linux input name was **Generic X-Box pad**. The physical input disappeared while the controller was off and returned after it reconnected to its plugged-in 2.4 GHz receiver. The new input instance provides the trigger for the [automatic reconnect refresh](reconnect.md).

The confirmation did not include a separate audio assessment, two documented suspend trials, a reboot test, firmware versions or a journal-confirmed hardware wake source. Those outcomes remain unverified for v0.19.0. The packaged field result applies to this reported connection and desktop.

## Reference environment

The [hardware and software list](#my-hardware-and-software) above owns the environment details. The [original power guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.29.0/docs/power/README.md) is the source of the Ultimate 3 description and the owner's report that an Xbox tap after connection restored the picture. It explicitly left the packaged v0.21.0 Xbox watcher unverified. Keep that personal-setup observation separate from the packaged reconnect result above. The original LAN interface was `enp4s0`; interface names and USB port paths are specific to that machine.

## USB wake observations

- Enable firmware/BIOS USB wake before expecting controller wake. Check `/proc/acpi/wakeup` for the host USB controller (this system exposed `XHC`).
- For the Steam Controller Puck, the receiver's USB `power/wakeup` was enabled, but its parent Terminus hub's wake setting was disabled. Enabling that parent hub allowed the Steam Controller to wake the PC.
- The 8BitDo receiver was behind a Genesys Logic hub. Its parent hub setting could be enabled, but writing to the receiver's `power/wakeup` was rejected. Moving the receiver directly to the motherboard did not make controller-button wake work in this setup.
- A software package cannot manufacture missing hardware/firmware remote-wake support. Do not claim generic 8BitDo wake support based on one receiver ID.
- USB port paths can change and direct sysfs writes are temporary. Use the [wake guide](wake.md) to preview the exact path and create a reversible rule for a supported receiver.

## HDMI/display observations

- Disabling `HDMI-A-1` failed because it was the only active output.
- Switching `HDMI-A-1` from `3840x2160@60` to `1920x1080@60` and back made the TV reacquire the signal.
- After the PC wakes, the owner presses [Xbox + X](display.md#map-a-controller-shortcut) to refresh the TV on demand. Steam Input sends the keyboard shortcut that runs `refresh-tv.sh` in Plasma.
- The owner reports that **the current setup no longer produces the HDMI soundbar pop**. The script runs `kscreen-doctor --dpms off`, waits two seconds and runs `kscreen-doctor --dpms on`. It requests no resolution or volume change. The helper's [screen refresh](display.md#refresh-all-screens-for-two-seconds) reproduces that sequence. The packaged version still needs a hardware test.
- During earlier mode changes, the soundbar popped even when PipeWire was muted. Resolution cycling remains opt-in. See the [display guide](display.md#optional-hdmi-mode-cycle) for precautions.
- Big Picture mode after resume may redraw the desktop UI, but it is not a proven replacement for a GPU modeset or HDMI link reset.

## Field reports

**Please help confirm other configurations.** Reports from other distributions, desktops, controllers, GPUs and connection paths are welcome, including failures and partial results. Start from the [configuration guide](configurations.md) and use the [configuration report template](https://github.com/SHRIVES93/button-buddy-95/issues/new?template=controller-report.md). A passing automated check does not make a setup personally tested or community-confirmed.

Use one report per controller, firmware, mode, connection path, desktop and app version. The offline tool reads the application version and your report files. It never scans devices, reads personal logs or sends a report. With a source checkout you can also use `python3 tools/hardware.py` in place of `button-buddy hardware`.

```sh
button-buddy hardware new ~/controller-test.json
```

Edit the JSON locally. Replace `version` with the installed build number if the checkout differs. Use short product names without personal names, serial numbers, URLs or addresses. Put the complete model name in the issue; shorten the JSON label if necessary to fit its 52-character limit. Keep unknown optional values as JSON `null`. Put the exact source commit, test date, installation method, kernel, GPU/driver and relevant firmware/BIOS settings in the issue's **Setup** section; do not add fields to the report JSON, whose schema is fixed.

| Field | What to enter |
| --- | --- |
| `controller`, `mode` | Model printed on the controller and selected mode, such as XInput. Include the model even if the receiver has a different name. |
| `firmware`, `receiver_firmware` | Version numbers when known. Keep receiver firmware null for wired and Bluetooth paths. |
| `distribution`, `desktop`, `session` | Distribution and desktop names with versions. Choose `wayland`, `x11` or `other` for the session. |
| `systemd`, `driver` | Optional systemd version and active driver, such as xpad. |
| `connection`, `usb_path` | Choose `receiver`, `wired` or `bluetooth`. Use `direct`, `hub` or `unknown` for USB and `none` for Bluetooth. |
| `usb_id` | Only the relevant vendor and product code from `button-buddy devices`, such as `2dc8:3109`. Use null for Bluetooth or unknown IDs. |
| `steam` | Choose `native`, `flatpak` or `absent`. |

### Repeat the trial twice

Save your work and keep a second way to wake the computer. Use `pass`, `fail`, `uncertain` or `untested` for each outcome except `pc_wake`. Leave skipped checks untested. Keep both entries even when only one trial is possible.

1. Suspend the PC. Wait for suspend to finish. Turn on the controller, note the time and wait for its receiver indication. Record `receiver_link` separately. Leave it untested without a receiver.
2. Wait at least 15 seconds without touching another input. If the PC still appears asleep, note the time before using the fallback wake method. Review `journalctl -b -u systemd-suspend.service` locally. Compare the resume event with both times. A resume before using the fallback, consistent with the controller attempt and no competing wake source, is `controller-journal`. A resume only after the fallback is `fallback-journal`. Record `uncertain` for ambiguous timing, other possible wake sources or an unavailable journal. Use `untested` if you skipped suspend. Timing alone cannot prove a device caused a wake.
3. With Linux awake, check button events in Steam and record `steam_input`. If configured, confirm that Big Picture was requested exactly once in `journalctl --user -b -u resume-display.service`. Record `big_picture_once`. Leave both untested without Steam.
4. If using the [TV shortcut](display.md#map-a-controller-shortcut), test Xbox/Guide/Home + X with the two-second DPMS refresh and record `tv_refresh` and `audio` independently. Check whether every screen returns and audio resumes normally. Skip resolution cycling for this trial.

### Review before sharing

```sh
button-buddy hardware check ~/controller-test.json
button-buddy hardware matrix ~/controller-test.json
```

The second command produces a Markdown table with one row per trial. Both commands accept multiple files. Validation checks structure and common address formats. Review every label for private details before sharing the table or JSON in a project issue. Leave raw logs, screenshots with personal details and unrelated devices out of the report. A validated file records an observation, and maintainers should review it before updating the reference matrix. When adding a community result, link the report and record the exact configuration, tested build and individual outcomes. Keep failed paths and untested behaviors visible; confirmation of one configuration does not cover a whole distribution or controller family.
