---
name: Configuration field report
about: Share results or fixes for a distribution, desktop or controller setup
title: "[Configuration] "
---

Thanks for helping test another setup. Successful configurations, failures and partial results are all useful. Use the [starting configurations](https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/configurations.md) and mark anything you did not try **untested**.

## Setup

Report one configuration per issue. Keep unknown details marked unknown.

- Test date:
- Button Buddy release or exact source commit (VERSION alone may not identify a source build):
- Installation method (native package, home installer or Setup AppImage):
- Distribution and version:
- Desktop and version; Wayland, X11 or Gaming Mode session:
- Kernel and systemd versions:
- GPU and graphics driver/version:
- Controller model, selected mode and firmware if known:
- Receiver model, USB ID and firmware if known; active input driver:
- Connection (2.4 GHz receiver, wired or Bluetooth); direct USB port or hub model/path:
- Motherboard/firmware and relevant USB wake settings if testing suspend:
- TV/display and audio path if testing picture recovery:
- Steam client (native, Flatpak or absent); Decky/plugin version if applicable:
- Selected trigger and any existing resume/TV scripts:

Omit serial numbers, addresses, usernames and private logs. These extra details belong here in the issue body; do not add fields to the app's fixed JSON report schema.

## How was this tested?

State whether you personally used this physical setup, ran a VM/container test or only reviewed the configuration. For automated checks, link the workflow run or record the exact commands, tested revision, result and anything simulated. Automated success alone does not confirm hardware behavior.

## What happened

Record installation, login/startup, update and removal results if tried. For the controller test, follow the [two-cycle field checklist](https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/hardware-notes.md#field-reports). If you only ran one trial, leave the second untested.

| Outcome | Trial 1 | Trial 2 |
| --- | --- | --- |
| Receiver connection | untested | untested |
| PC wake and observed wake source | untested | untested |
| TV refresh with selected trigger | untested | untested |
| Audio after refresh/resume | untested | untested |
| Steam controller input | untested | untested |
| Big Picture requested exactly once | untested | untested |
| Optional Xbox/Guide/Home + X shortcut | untested | untested |

A lit receiver does not establish PC wake, and a passing command does not establish a visible picture. Include a reviewed JSON/table from `button-buddy hardware` if available; the field checklist explains how to create and validate one locally.

## Fixes, workarounds or remaining problems

Include the steps that helped, what failed, what remains untested and a pull request link if you are contributing a fix. Review any attachments for personal information before posting.
