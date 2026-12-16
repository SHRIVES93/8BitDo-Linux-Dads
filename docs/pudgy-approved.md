# Pudgy Approved

<img align="right" src="../assets/guides/pudgy-lab.png" width="132" alt="Pudgy in safety goggles inspecting a controller and circuit board">

Welcome to **Pudgy’s Hardware Lab**. Before you buy a controller or spend a night troubleshooting, check the badge next to the feature you care about.

Each badge covers **one feature on one setup**. A controller might bring the picture back on an awake PC while wake from sleep is still untested.

<br clear="right">

## What the badges mean

| Badge | What it means |
| --- | --- |
| <img src="../assets/guides/badge-approved.png" width="200" alt="Pudgy Approved"> | **Pudgy Approved** — I personally tested this feature on the listed hardware and confirmed it works. This is the only badge that carries my personal approval. |
| <img src="../assets/guides/badge-community.png" width="200" alt="Community Verified"> | **Community Verified** — A community member tested the feature on real hardware and shared their setup, steps and successful result. I haven’t verified it myself yet. |
| <img src="../assets/guides/badge-partial.png" width="200" alt="Partially Supported"> | **Partially Supported** — The feature works with a limitation, needs a workaround or behaves inconsistently. Check the report for what to expect. |
| <img src="../assets/guides/badge-untested.png" width="200" alt="Untested"> | **Untested** — We don’t have a conclusive hands-on result for this combination yet. A passing build or a detected receiver alone can’t tell us whether it works. |
| <img src="../assets/guides/badge-unsupported.png" width="200" alt="Unsupported"> | **Unsupported** — Testing confirmed the feature doesn’t work on this setup. The report explains how that was established. A single failed attempt is inconclusive. |

If a test reveals a limitation, use **Partially Supported** even when I ran the test myself. Name the tester in the report and link to the evidence. If reports disagree, keep both visible and explain what differed.

## What to look for

Each approval lists the controller and receiver, how they were connected, the Linux setup, the PudgyPad version or commit, and the test date. I’ll include the steps I took, the result I saw, and any workarounds or limits. An untested feature stays open.

## Results so far

The **Verified** filter in controller setup lists models with a working setup I tested. Colorways share that badge for the recorded 2.4 GHz receiver setup. An 8BitDo USB Wireless Adapter and direct Bluetooth each require their own trials. Check the connection and mode below before choosing one. Bluetooth, USB wake and TV recovery each need separate evidence.

### 8BitDo Ultimate 3-mode Controller for Xbox

<img src="../assets/guides/badge-approved.png" width="155" alt="Pudgy Approved">

I used the **Rare 40th Anniversary Edition** with its 2.4 GHz receiver in XInput mode on CachyOS and KDE Plasma Wayland. [My setup and input checks](hardware-notes.md#my-hardware-and-software) include the receiver and reconnect observations. Other finishes share this setup in the picker. I tested the Rare edition.

### 8BitDo Pro 3 with a direct 2.4 GHz receiver

I tested S/X mode on CachyOS with KDE Plasma Wayland on December 16, 2026.
See the [two trials and setup details](hardware-notes.md#pro-3-direct-usb-test)
for the tested build, USB path, earlier missed presses and audio observations.

| Badge | What I confirmed on this setup |
| --- | --- |
| <img src="../assets/guides/badge-approved.png" width="155" alt="Pudgy Approved"> | XInput started at login, reconnected after sleep and survived a reboot. The shared hub setting persisted. Tapping ♥ after reconnecting restored the TV picture in both trials. |
| <img src="../assets/guides/badge-partial.png" width="155" alt="Partially Supported"> | The PC resumed with shared hub wake enabled. Linux could not identify the wake source. HDMI audio recovery remains inconsistent. |
| <img src="../assets/guides/badge-untested.png" width="155" alt="Untested"> | Switch layout, Bluetooth and wired operation still need hands-on checks. |

The [compatibility matrix](hardware-notes.md#compatibility-matrix) keeps the earlier hub result separate.

Trying a different setup? [Share a field report](hardware-notes.md#field-reports). A failed test can save someone else an evening. Community reports and automated checks help me decide what to try next. I’ll mark a feature Pudgy Approved once I’ve confirmed it myself.

[Back to Meet Pudgy](../README.md#meet-pudgy)
