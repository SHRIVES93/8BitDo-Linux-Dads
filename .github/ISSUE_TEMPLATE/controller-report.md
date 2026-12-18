---
name: Configuration field report
about: Share whole-build power/CEC results or fixes for a distribution, desktop or controller setup
title: "[Configuration] "
---

Thanks for helping test another setup. Successes, failures and partial results all help. For controller reports, fill in the relevant setup fields and trial table below. Skip the whole-build section unless you tested those features. Mark skipped tests **untested**.

Need help before testing? [Request a setup guide](https://github.com/SHRIVES93/pudgypad/issues/new?template=device-verification.yml) or see the [starting configurations](https://github.com/SHRIVES93/pudgypad/blob/main/docs/configurations.md).

## Setup

Report one configuration per issue. Keep unknown details marked unknown.

For a controller guide, enter the printed model alone and put `2.4 GHz receiver`, `USB cable` or `Bluetooth` on the connection line. Leave those two fields blank for whole-build reports. Find the [generated guide](https://github.com/SHRIVES93/pudgypad/actions/workflows/controller-guide.yml) by issue number.

- Test date:
- PudgyPad release or exact source commit (VERSION alone may not identify a source build):
- Installation method (native package, home installer or Setup AppImage):
- Distribution and version:
- Desktop and version; Wayland, X11 or Gaming Mode session:
- Kernel and systemd versions:
- GPU and graphics driver/version:
- Controller model for verification:
- Connection to test:
- Controller mode and firmware if known:
- Receiver model, USB ID and firmware if known; active input driver:
- Direct USB port or hub model/path:
- Motherboard/firmware and relevant USB wake settings if testing suspend:
- CPU and power-supply models; motherboard revision and BIOS date if known:
- NIC model/revision, PCI or USB vendor/product ID, onboard/add-in/USB path, driver/version and firmware if testing WOL:
- TV/display and audio path if testing picture recovery:
- TV, GPU/driver, CEC adapter and AV receiver/soundbar models/firmware and connection order if testing CEC:
- Steam client (native, Flatpak or absent); Decky/plugin version if applicable:
- Selected trigger and any existing resume/TV scripts:
- Baseline and BIOS changes, OS changes and added hardware, independently yes/no/unknown:

Omit serial numbers, addresses, usernames and private logs. For whole-build WOL, CEC and USB power/wake tests, use the separate [system capability report](https://github.com/SHRIVES93/pudgypad/blob/main/docs/hardware-notes.md#system-capability-reports), available as an app draft or through `pudgypad hardware system-new system-test.json`. Keep each report’s JSON fields intact. Put extra context and public source URLs in this issue.

## How was this tested?

For a controller bug or compatibility claim, include [hands-on evidence](https://github.com/SHRIVES93/pudgypad/blob/main/CONTRIBUTING.md#help-confirm-another-configuration). Use the trial table below or link a report for this build and setup. Redact any supporting logs, screenshots or clips before sharing.

- Steps to reproduce:
- Expected result:
- Observed result or link to the test report:

State whether you personally used this physical setup, ran a VM/container test or only reviewed the configuration. For automated checks, link the workflow run or record the exact commands, tested revision, result and anything simulated. Automated success alone does not confirm hardware behavior.

## What happened

Record installation, login/startup, update and removal results if tried. For the controller test, follow the [two-cycle field checklist](https://github.com/SHRIVES93/pudgypad/blob/main/docs/hardware-notes.md#field-reports). If you only ran one trial, leave the second untested.

| Outcome | Trial 1 | Trial 2 |
| --- | --- | --- |
| Receiver connection | untested | untested |
| PC wake and observed wake source | untested | untested |
| TV refresh with selected trigger | untested | untested |
| Audio after refresh/resume | untested | untested |
| Steam controller input | untested | untested |
| Big Picture requested exactly once | untested | untested |
| Optional Xbox/Guide/Home + X shortcut | untested | untested |

A lit receiver alone cannot confirm PC wake. Check PC wake and picture separately. If you made a controller report, review the JSON or the table from `pudgypad hardware matrix controller-test.json` before sharing it.

## Whole-build power and CEC results, if tested

Attach a reviewed system-report JSON, or fill the table below. Choose **not tested**, **works**, **intermittent**, **fails** or **unsupported** for each row. Leave unrelated tests untested. Name the sender, actual action, power state, attempt counts when known and observed response. A configured flag, powered USB port or awake packet capture cannot stand in for a successful wake.

| Behavior | Result | Reviewed evidence and required changes |
| --- | --- | --- |
| WOL from sleep | not tested | |
| WOL from full shutdown (S5) | not tested | |
| USB standby power in sleep | not tested | |
| USB standby power after shutdown | not tested | |
| USB input wakes the PC from sleep | not tested | |
| USB input starts the PC after shutdown | not tested | |
| CEC powers on the TV | not tested | |
| CEC selects the TV input | not tested | |
| CEC wakes the PC from sleep | not tested | |
| CEC starts the PC after shutdown | not tested | |
| Optional remote power button starts a shut-down PC | not tested | |

For **unsupported**, include affirmative documentation for the exact model/action/state: manual title/revision/page, its relevant scope and a matching primary-source link. Failure alone is not proof of missing capability. If the same behavior worked only after a BIOS/OS change or an added adapter, record that change; do not combine it with earlier default-setting results. Keep a new snapshot for materially changed configurations. An all-working or out-of-box claim needs the complete stated set tested on the same build and known baseline.

## Fixes, workarounds or remaining problems

Include the steps that helped, what failed, what remains untested and a pull request link if you are contributing a fix. Review any attachments for personal information before posting.
