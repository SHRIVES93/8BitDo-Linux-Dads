<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# My tested setup and recorded results

I built PudgyPad for my Linux gaming PC. These results cover only the features, builds and connections I tested. For other distributions, see [starting configurations and testing limits](configurations.md).

## My hardware and software

| Part | Recorded setup |
| --- | --- |
| PC and graphics | Desktop PC with NVIDIA RTX 4090 |
| Distribution and session | CachyOS, KDE Plasma on Wayland, systemd |
| Motherboard and BIOS, recorded December 14, 2026 | Gigabyte Z390 AORUS MASTER-CF, BIOS F11l dated September 16, 2020; board revision not recorded |
| Kernel in the December 14 investigation | `6.18.67-1-cachyos-lts`; the selected sleep mode was `deep` |
| Ethernet paths in that investigation | ASUS XG-C100C add-in card with Aquantia AQC113CS, `atlantic` driver and firmware 1.3.31; a separate motherboard Ethernet port was used for the later direct wake test |
| Display and audio | 4K HDMI TV/display and soundbar chain |
| Steam | Native Linux Steam in my desktop session. My login entry used `/usr/bin/steam` |
| Personal controller | **8BitDo Ultimate 3-mode Wireless Controller Rare 40th Anniversary Edition**, confirmed December 13, 2026. I used the 2.4 GHz USB receiver in XInput mode |
| Packaged reconnect test | Gamepad input `2dc8:2031`, named **Generic X-Box pad** by Linux, with build **v0.19.0** |
| Other recorded USB paths | **8BitDo Pro 3 Receiver** `2dc8:3109` through a Genesys Logic hub and directly to the motherboard; **Steam Controller Puck** `28de:1304` through a Terminus hub |

The model printed on my controller and the USB names Linux reports can differ. A receiver label alone cannot identify the controller paired to it. I kept each USB ID and connection path separate.

The motherboard, BIOS and kernel details apply only to my [Wake-on-LAN investigation](#wake-on-lan-investigation-on-december-14-2026). I didn’t record those details for the controller tests. Exact TV, soundbar and HDMI cable models, cable length, controller and receiver firmware, graphics driver and desktop versions are unknown.

## Compatibility matrix

Read each row as one result for the listed connection and test.

| Device and connection | Receiver or input | PC wake from suspend | TV refresh and sound |
| --- | --- | --- | --- |
| Steam Controller Puck `28de:1304` through a Terminus hub | Puck detected | Woke the PC after enabling wake on the hub | Unverified |
| 8BitDo Pro 3 receiver `2dc8:3109` through a Genesys hub | Receiver detected | No wake reported after enabling the parent hub | Unverified for this path |
| [Pro 3 on a direct USB case port](#pro-3-direct-usb-test), S/X, 2.4 GHz | XInput returned after reboot and reconnect | Two resumes with shared hub wake enabled. Exact source uncertain. | ♥ restored the picture. HDMI audio was inconsistent. |
| 8BitDo receiver connected directly to the motherboard | I saw a steady light and felt the controller vibrate | No wake reported | Unverified for this path |
| Steam Input Xbox/Guide/Home + X after the PC wakes | Controller shortcut reached Plasma | Already awake | My DPMS script restored the picture without a soundbar pop |
| Bluetooth or wired 8BitDo controller | Unverified | Unverified | Unverified |
| Build v0.19.0, 8BitDo 2.4 GHz gamepad input `2dc8:2031` | Input disappeared when the controller turned off and returned on reconnect | Not established by this test | The TV refreshed automatically on reconnect. I did not record an audio result. |

A receiver light can come on while the PC stays asleep. A blank TV can hide an awake PC. I did not record paired timestamps for the button press and resume events. Use the [field checklist](#field-reports) to test your setup.

## Packaged reconnect test on December 13, 2026

On CachyOS, I installed package **v0.19.0**, enabled the watcher with `--id 2dc8:2031 --apply` and confirmed [automatic TV refresh on reconnect](reconnect.md). Linux identified the input as **Generic X-Box pad**. It disappeared when I turned off the controller and reappeared when it reconnected to its 2.4 GHz receiver.

I didn’t record a separate audio result, two suspend trials, a reboot test, firmware versions or a journal-confirmed wake source. This result covers only reconnect on that build and desktop.

## Wake-on-LAN investigation on December 14, 2026

I tested an add-in network card and the motherboard Ethernet port with firmware wake settings configured. The onboard port showed an active link, magic-packet wake enabled and device wake permission enabled. I didn’t record its exact controller model or driver version.

| Path and test | Recorded observation | What remains untested |
| --- | --- | --- |
| Home Assistant in Docker Swarm sending to the add-in NIC or onboard port | No matching packet appeared in the awake PC's packet capture when the configured dashboard button was pressed | Delivery through that application/container path was not established; this is not evidence that either NIC lacks wake support |
| ASUS add-in NIC, sleep and full-shutdown attempts | Neither attempt woke the PC after I enabled device wake permission | Magic-packet delivery for those attempts was not established; the result does not identify a hardware limitation or determine the later direct onboard shutdown result |
| Direct Ubuntu `wakeonlan` sender to the onboard port while the PC was awake | A magic packet appeared in the target port's capture | Arrival while awake does not establish wake from sleep or full shutdown |
| Same direct sender, onboard port, PC asleep | The PC did not resume | A failed attempt on this configuration does not establish universal hardware incompatibility or identify the cause |
| Direct sender, onboard port, PC fully shut down | Not tested in the recorded investigation | Full-shutdown wake remains untested even though the awake capture succeeded |
| Remote power button | Chosen as the next approach | Installation and successful operation were not reported |

These network tests tell us nothing about HDMI-CEC, USB standby power or USB wake after shutdown. I didn’t record an app build or verify report generation during these tests. I’ve omitted network addresses, MAC addresses and raw captures.

## Reference environment

I ran a long HDMI cable from the basement PC to the living-room TV. On my setup, tapping Xbox/Guide/Home after the receiver connected restored the picture. I did not verify the packaged v0.21.0 button watcher. The [reconnect test](#packaged-reconnect-test-on-december-13-2026) used a different trigger. My LAN interface was `enp4s0`. Use the interface and USB paths from your own PC.

## USB wake observations

- Enable firmware/BIOS USB wake before expecting controller wake. Check `/proc/acpi/wakeup` for the host USB controller (this system exposed `XHC`).
- For the Steam Controller Puck, the receiver's USB `power/wakeup` was enabled, but its parent Terminus hub's wake setting was disabled. Enabling that parent hub allowed the Steam Controller to wake the PC.
- The 8BitDo receiver was behind a Genesys Logic hub. Its parent hub setting could be enabled, but writing to the receiver's `power/wakeup` was rejected. Moving the receiver directly to the motherboard did not make controller-button wake work in this setup.
- A software package cannot manufacture missing hardware/firmware remote-wake support. Do not claim generic 8BitDo wake support based on one receiver ID.
- USB port paths can change and direct sysfs writes are temporary. Use the [wake guide](wake.md) to preview the exact path and create a reversible rule for a supported receiver.

### Pro 3 direct USB test

**December 16, 2026 · [Arch preview 1ca31ed](https://github.com/SHRIVES93/pudgypad/actions/runs/49723841595)**. I tested the Pro 3 in S/X mode on CachyOS, kernel `6.18.67-1-cachyos-lts`, Plasma Wayland and native Steam. The supplied 2.4 GHz receiver was in a case port with no intervening hub. I used the dock for charging.

The receiver changed from `2dc8:3109` at idle to `2dc8:310b` with the pad on. Neither ID had its own wake switch. I enabled **Shared hub wake** in the app. The rule saved the original disabled state. After a full restart the same root was enabled and the XInput layout started at login without reopening PudgyPad.

| Trial | PC and controller | Picture and audio |
| --- | --- | --- |
| Before reboot | Linux resumed from deep sleep and XInput reconnected. | I tapped ♥ after reconnecting. The picture returned. No matching ALSA broken-pipe error appeared during this refresh. |
| After reboot | Linux resumed, the receiver returned to its active ID and XInput reconnected. | ♥ restored the picture again. PipeWire logged ALSA errors before the refresh, including during resume. |

Linux did not identify what woke the PC. In the second trial it logged resume before the receiver returned to its active ID. Other devices on the same root can wake the PC. These trials leave the wake source, the effect of removing the dock alone and the reliability of HDMI audio open.

Earlier attempts missed the Home shortcut. After a button check restarted the Pro 3 service, the first solo ♥ tap worked. The successful post-reboot trial required no manual restart. Steam listed physical and virtual inputs, so check for duplicate button presses. Switching layouts, Bluetooth, wired operation and restoring the persistent rule on physical hardware still need testing.

#### Earlier temporary test

On December 15, 2026, a tester reported one successful wake with the [8BitDo Pro 3](controllers/pro3.md#check-receiver-wake-without-moving-the-layout) in S/X mode. The 2.4 GHz receiver was in a PC case port with no intervening USB hub. The PC ran CachyOS, kernel `6.18.67-1-cachyos-lts`, KDE Plasma Wayland and preview build `5b29d56`.

- Both idle `2dc8:3109` and active `2dc8:310b` lacked a receiver wake switch. A separate test temporarily enabled wake on the shared USB root hub while the controller was idle.
- Linux entered deep sleep (S3) and resumed as the receiver returned to its active ID. The test restored the hub’s original disabled setting. Linux did not identify a unique wake source.
- PudgyPad restored XInput and refreshed the displays. Steam received a Big Picture request. An awake Home + X test also restored the picture and opened Big Picture.

The earlier hub observation remains separate. This trial leaves receiver-only wake, the effect of removing the dock alone, audio and reboot persistence unverified.

## HDMI/display observations

- Disabling `HDMI-A-1` failed because it was the only active output.
- Switching `HDMI-A-1` from `3840x2160@60` to `1920x1080@60` and back made the TV reacquire the signal.
- After the PC wakes, I press [Xbox/Guide/Home + X](display.md#map-a-controller-shortcut) to refresh the TV on demand. Steam Input sends the keyboard shortcut that runs `refresh-tv.sh` in Plasma.
- My initial DPMS script restored the picture quietly. The packaged [screen refresh](display.md#refresh-all-screens-for-two-seconds) also restored the picture in the Pro 3 trials. It turns the screens off for two seconds and back on without changing resolution or volume.
- The loud sound returned on the earlier preview. PipeWire logged ALSA broken pipes on the Sonos Dolby Digital 5.1 output over NVIDIA HDMI both around a refresh and independently of one. The NVIDIA driver also logged a display flip timeout during suspend. The timing does not establish a cause or prove an audible pop in either December 16 trial.
- Switching display modes caused a loud soundbar pop even when PipeWire was muted. Resolution cycling remains opt-in. See the [display guide](display.md#optional-hdmi-mode-cycle) for precautions.
- Big Picture mode after resume may redraw the desktop UI, but it is not a proven replacement for a GPU modeset or HDMI link reset.

## Field reports

**Please help confirm other configurations.** Reports from other distributions, desktops, controllers, GPUs and connection paths are welcome, including failures and partial results. Start from the [configuration guide](configurations.md) and use the [configuration report template](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md). A passing automated check does not make a setup personally tested or community-confirmed.

For a whole build's WOL, CEC and power behavior, use [system capability reports](#system-capability-reports). Use one controller report per controller, firmware, mode, connection path, desktop and app version. The offline report commands read the application version and your report files. They never scan devices, read personal logs or send a report. From a checkout, `python3 tools/hardware.py new ~/controller-test.json` creates the same draft as the installed command below.

```sh
pudgypad hardware new ~/controller-test.json
```

Edit the JSON locally. Replace `version` with the installed build number if the checkout differs. Use short product names without personal names, serial numbers, URLs or addresses. Put the complete model name in the issue; shorten the JSON label if necessary to fit its 52-character limit. Keep unknown optional values as JSON `null`. Put the exact source commit, test date, installation method, kernel, GPU/driver and relevant firmware/BIOS settings in the issue's **Setup** section; do not add fields to the report JSON, whose schema is fixed.

| Field | What to enter |
| --- | --- |
| `controller`, `mode` | Model printed on the controller and selected mode, such as XInput. Include the model even if the receiver has a different name. |
| `firmware`, `receiver_firmware` | Version numbers when known. Keep receiver firmware null for wired and Bluetooth paths. |
| `distribution`, `desktop`, `session` | Distribution and desktop names with versions. Choose `wayland`, `x11` or `other` for the session. |
| `systemd`, `driver` | Optional systemd version and active driver, such as xpad. |
| `connection`, `usb_path` | Choose `receiver`, `wired` or `bluetooth`. Use `direct`, `hub` or `unknown` for USB and `none` for Bluetooth. |
| `usb_id` | Only the relevant vendor and product code from `pudgypad devices`, such as `2dc8:3109`. Use null for Bluetooth or unknown IDs. |
| `steam` | Choose `native`, `flatpak` or `absent`. |

### Repeat the trial twice

Save your work and keep a second way to wake the computer. Use `pass`, `fail`, `uncertain` or `untested` for each outcome except `pc_wake`. Leave skipped checks untested. Keep both entries even when only one trial is possible.

1. For each [wireless wake trial](user-guide.md#test-wireless-controller-wake), leave a USB receiver plugged in and turn off its controller before suspend. For PC Bluetooth, keep the controller connected until the PC sleeps, then turn it off if needed. Once it has been asleep for 15 seconds (20 for a docked Pro 3), turn on the controller, note the time and wait for its receiver indication. Record `receiver_link` separately. Leave it untested without a receiver.
2. Wait at least 15 seconds without touching another input. If the PC still appears asleep, note the time before using the fallback wake method. Review `journalctl -b -u systemd-suspend.service` locally. Compare the resume event with both times. A resume before using the fallback, consistent with the controller attempt and no competing wake source, is `controller-journal`. A resume only after the fallback is `fallback-journal`. Record `uncertain` for ambiguous timing, other possible wake sources or an unavailable journal. Use `untested` if you skipped suspend. Timing alone cannot prove a device caused a wake.
3. With Linux awake, check button events in Steam and record `steam_input`. If configured, confirm that Big Picture was requested exactly once in `journalctl --user -b -u resume-display.service`. Record `big_picture_once`. Leave both untested without Steam.
4. If using the [TV shortcut](display.md#map-a-controller-shortcut), test Xbox/Guide/Home + X with the two-second DPMS refresh and record `tv_refresh` and `audio` independently. Check whether every screen returns and audio resumes normally. Skip resolution cycling for this trial.

### Review before sharing

```sh
pudgypad hardware check ~/controller-test.json
pudgypad hardware matrix ~/controller-test.json
```

The second command produces a Markdown table with one row per trial. Both commands accept multiple files. Validation checks structure and common address formats. Review every label for private details before sharing the table or JSON in a project issue. Leave raw logs, screenshots with personal details and unrelated devices out of the report. A validated file records an observation, and maintainers should review it before updating the reference matrix. When adding a community result, link the report and record the exact configuration, tested build and individual outcomes. Keep failed paths and untested behaviors visible; confirmation of one configuration does not cover a whole distribution or controller family.

## System capability reports

**Help identify complete living-room builds that work with their original settings.** Report failures, intermittent behavior and partial tests as well as successes. Record which features needed BIOS settings, OS changes or extra hardware so a successful modified build is distinguishable from one that worked without them. One passing feature does not establish that the rest of the build works.

Choose **Help & recovery → Explore wake options → Download system report draft**. You can also create and check a draft in the terminal.

```sh
pudgypad hardware system-new ~/system-test.json
pudgypad hardware system-check ~/system-test.json
```

The first command creates a new private file and refuses to overwrite an existing one. It uses the application's version and fills hardware and configuration details with `unknown` and every outcome with `not_tested`. It does not inspect the PC, collect addresses or logs, change settings, put the PC to sleep or perform a hardware test. The second command accepts an unfinished draft and checks its structure. From a checkout, use `python3 tools/hardware.py system-new` with the same file path.

### Record one build and configuration

Edit the JSON locally. Keep its fixed fields, `kind: "system"` and `schema: 1`. Unknowns are the literal string `unknown`, not a guessed value, an empty string or `null`. A report describes one configuration: use another file if you change a BIOS setting, driver, NIC, receiver, USB path or adapter between tests. Do not combine successes from different configurations into an all-working build.

| Fields | What to record when known |
| --- | --- |
| `version`, `source_commit`, `test_date` | Tested PudgyPad version, exact source commit if relevant, and date as `YYYY-MM-DD`. The draft's version identifies its source build; correct it if the tested build differs. Dates and source commits can remain `unknown`. |
| `hardware.system` | CPU and power-supply models. |
| `hardware.motherboard` | Vendor, complete model, board revision, BIOS version and BIOS date as `YYYY-MM-DD`. |
| `hardware.network` | Exact NIC model/revision, non-unique PCI or USB vendor/product ID, connection type, driver/version and firmware. Choose `onboard`, `pcie`, `usb`, `other` or `unknown` for `connection`. |
| `hardware.usb` | Controller and receiver models/firmware, relevant vendor/product USB ID, host-controller model, the tested port and intervening hub model. Record only the path being tested. |
| `hardware.display` | GPU/driver, TV/firmware, AV receiver or soundbar/firmware, any CEC adapter, and the connection order. HDMI picture recovery is not itself a CEC test. |
| `hardware.power_button` | Optional remote power-button model and connection. A planned device can remain unknown and its result must remain untested. |
| `software` | Distribution, kernel, desktop, session, selected sleep mode, systemd and installation method. Keep public version labels; omit private build suffixes. |
| `changes` | Independently record `yes`, `no` or `unknown` for `bios`, `os` and `add_on_hardware`. Several can be `yes`. In `details`, describe the baseline and the actual settings or additions. Use `no` only when you know that category was unchanged. |

Use short reviewed product/version text, not serial numbers, hostnames, usernames, MAC/IP addresses or raw command output. Product fields allow up to 120 plain ASCII characters; `evidence` and change `details` allow up to 500 on one line. Public PCI/USB vendor-product codes such as `1234:abcd` are useful; unique device identifiers are not. **URLs and primary-source links belong in the issue body**, because the JSON text validator rejects URLs. A reference in JSON can name a public manual, revision, page and applicable model; include the matching source link when sharing the issue.

### Keep each behavior separate

| Result keys | Scope of the test |
| --- | --- |
| `wol_sleep`, `wol_shutdown` | A magic packet actually resumes the PC from sleep or starts it after full OS shutdown. Record the sender and delivery path in the evidence, without addresses. |
| `usb_power_sleep`, `usb_power_shutdown` | The selected USB port supplies power in that state. This does not establish that input can wake the PC. |
| `usb_wake_sleep`, `usb_wake_shutdown` | Input through the named controller/receiver and port actually wakes or starts the PC. |
| `cec_tv_power`, `cec_input_switch` | A CEC action actually powers on the TV or selects the intended input. Record the direction and adapter/TV path. |
| `cec_pc_wake_sleep`, `cec_pc_wake_shutdown` | A CEC action from the named TV/remote path actually wakes or starts the PC in the stated power state. |
| `remote_power_button_shutdown` | The optional remote button starts a fully shut-down PC. Merely buying or installing it is not a successful test. |

`shutdown` means full OS shutdown (S5) with standby power still available. It does not mean sleep, hibernation, a reboot or removal of mains power. `sleep` can use different modes; record `deep`, `s2idle`, `other` or `unknown` in the software context. Save work and keep a fallback way to wake or start the PC before doing any voluntary power test. The reporting commands perform none of these tests.

Each result contains `status`, `basis` and `evidence`:

| Status | Required basis and useful evidence |
| --- | --- |
| `not_tested` | No functional result. `basis` starts as `unknown`. A `precheck` can describe a wake flag, powered receiver or awake packet capture while the functional outcome stays untested. Documentation can also be recorded without claiming a successful test. |
| `works` | `observation`: describe the action, power state and observed response. Include the number of attempts if known; one success does not establish reliability. |
| `intermittent` | `observation`: describe both successes and failures on the same unchanged configuration, with attempt counts when known. |
| `fails` | `observation`: describe the attempted action and what failed. An unsuccessful attempt does not establish missing hardware capability. |
| `unsupported` | `documentation`: identify affirmative evidence excluding that exact model/action/state. Name the source and scope in `evidence` and supply its primary-source link in the issue body. A failed test alone is insufficient. |

For example, an observed sleep failure can be recorded as:

```json
"wol_sleep": {
  "status": "fails",
  "basis": "observation",
  "evidence": "One direct LAN attempt after sleep; PC remained asleep until the case button was used."
}
```

A configured WOL flag is only a precheck. A packet captured while the PC is awake establishes that delivery path at that time; it does not establish sleep or shutdown wake. If a Home Assistant/container path delivers no packet, record that limitation without treating it as a definitive NIC-wake failure. Likewise, USB power is separate from USB wake, and a GPU/firmware capability claim is separate from an observed CEC action.

### Review and contribute the system report

After recording at least one result, run:

```sh
pudgypad hardware system-check --require-result ~/system-test.json
```

This rejects an all-untested draft and requires an evidence description for claimed results, including an affirmative source for `unsupported`. It checks structure and common private-address patterns; it cannot verify the truth, completeness or privacy of arbitrary text. Review the complete file yourself before attaching it to the [configuration report issue](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md). Include any matching public source links in the issue body. Nothing uploads automatically.

Maintainers should preserve the exact configuration, test date, build, evidence and known limitations when reviewing a submission. Keep conflicting reports, modifications and untested outcomes visible. Validation or moderation does not independently reproduce the hardware test. No automatic overall compatibility or out-of-box certification is generated. A whole-build recommendation needs all of its stated behaviors verified on the same configuration and an explicit, known baseline; unknowns or required tweaks/add-ons must remain visible. The separate controller report can add Steam input, picture and audio observations without changing this format.
