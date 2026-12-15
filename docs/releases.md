<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Release checklist

Test the exact files people will download. Keep the candidate marked as a
prerelease until the builds pass, a reviewer accepts the physical results
and the release notes describe the limits of that evidence.

[Choose a channel](release-channels.md) · [Publish a candidate](publishing.md#publish-a-preview) · [Record acceptance](acceptance/README.md)

## Field validation

Start with the [reference setup](hardware-notes.md) on CachyOS, KDE Plasma
Wayland and native Steam. Record each configuration separately. A passing
result applies only to the build, hardware and action you tested.

### Identify the candidate

Open a [configuration report](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md).
Put details outside the [controller report schema](hardware-notes.md#field-reports)
in the issue body. Omit addresses, serial numbers and private logs.

| Record | Include |
| --- | --- |
| Release | Fixed tag, release URL, full 40-character commit and links to Linux, Decky and AppImage builds for that commit |
| Downloads | Host version, installation method, exact filenames and verified SHA-256 values, including the matching plugin if tested |
| System | Tester, date, distro, kernel, systemd, desktop and session, GPU and driver, Steam installation |
| Hardware | Controller and receiver models, firmware if known, mode, USB ID, port and hubs, display and audio connections |

### Check installation and controls

- [ ] Follow the [installation guide](getting-started/install.md). Use one method at a time. Record dependency and administrator prompts. Sign out and back in, launch PudgyPad and check the services.
- [ ] Check controller navigation, menus, headings, help, test questions and zoom from the couch. Reopen the browser app during a task and confirm it recovers the result without repeating the action.
- [ ] Check wired USB, a 2.4 GHz receiver, first and repeat Bluetooth pairing, and a missing controller. Record the driver and physical input. Verify identical receivers on different ports and the exact adapter behind a Bluetooth controller.
- [ ] Review USB wake changes before applying them. Test cancellation, removal, replacement and retry. Check persistent on and off choices after reconnecting and rebooting, including shared hubs. Select the intended settings for the physical trials.
- [ ] On Plasma, test one Xbox/Guide/Home tap after connection and confirm later taps reach Steam without another refresh. Test automatic reconnect separately with only one trigger enabled.
- [ ] Try an unused and an occupied keyboard shortcut. Check the keyboard and [Steam Input mapping](user-guide.md#repeat-the-refresh-with-xboxguidehome--x) after signing back in. Preserve personal shortcuts and Steam layouts.

### Repeat the physical trial twice

**Save your work and keep a keyboard or power button within reach.** Follow
the [two-trial procedure](hardware-notes.md#repeat-the-trial-twice). For each
attempt record whether the receiver connected, when Linux resumed and what
the journal shows. A light or vibration alone cannot prove the PC woke. If you need the fallback, record that and continue testing.

| Check after resume | Record for each trial |
| --- | --- |
| Controller input | Whether Steam receives the buttons and sticks |
| Big Picture | Which service or hook sent the request and how many times. Expect one request when enabled. Stopping the listener should leave Steam running. |
| TV refresh | Whether Xbox/Guide/Home + X runs the two-second screen refresh and every display returns |
| Picture | Whether the TV shows the game on the intended input |
| Audio | Whether sound returns normally |

Test installation, both cycles, updates and removal on CachyOS Plasma
Wayland, Ubuntu GNOME and Fedora. Cover native Steam, Flatpak Steam and no
Steam, including journal diagnostics. Use the [desktop-specific checks](configurations.md).
Record unavailable combinations as untested.

**Disconnect affected audio equipment before testing HDMI mode changes.**
Test mode changes separately from screen refresh on Plasma. Record modes
before and after, including multiple displays, a disconnected output,
a non-60 Hz mode and an interrupted restore.

### Check optional Decky integration

Use the matching ZIP and the [Decky guide](decky.md). Check loading,
controller navigation in native Steam Big Picture, API status, shared settings,
confirmed TV refresh and opening the app. Removing the plugin should leave
the host services and settings intact. Record unavailable tests as untested.
The automated Decky build and archive checks are required either way.

### Check recovery and removal

- [ ] Before testing an update, back up the settings file shown by `pudgypad config` and record service states, personal TV shortcuts and Steam bindings. Test updates on a disposable installation when a starting build is available. Record both builds, preserved settings and which executable the enabled services use.
- [ ] Check [home recovery](home-recovery.md) and [rollback](#rolling-back). Never cut power to simulate a fault.
- [ ] Follow the [removal steps](getting-started/install.md#service-and-removal). Undo managed USB rules separately before removal. Verify managed services and shortcuts are gone and personal files and mappings remain. Reinstall the same candidate to check saved settings.

### Review the evidence

- [ ] Record each outcome as `pass`, `fail`, `uncertain` or `untested`. Document workarounds, unavailable configurations and unresolved regressions. A failed wake test can coexist with successful TV recovery.
- [ ] Check the release notes, required PR checks, exact-commit builds and published files. Compare each file with the tested artifact or [verified provenance](publishing.md#verify-durable-build-provenance).
- [ ] Submit the [reviewed acceptance record](acceptance/README.md) in a documentation PR. Approve only the passing features in the tested environments. Follow the [promotion procedure](publishing.md#prepare-and-promote-a-stable-candidate) without changing the tested files.

## Rolling back

Use a fixed tag and its matching downloads. Save the configuration and
login repair profile privately. Undo [managed USB rules](wake.md#remove-a-plan)
and [TV shortcuts](display.md#remove-the-shortcut) before removing the tools.
Finish any [pending recovery](home-recovery.md) first. Reinstall using the
same installation method, restore only compatible settings and check
`pudgypad config` and `pudgypad status`.

## Release boundaries

Stable approval covers the tested features and configurations only. The optional Decky companion is
experimental. Test Steam Deck Gaming Mode, Armada, Flatpak Steam and each
desktop separately. Store listings require separate submissions.

PudgyPad can request installed Linux drivers. Adding kernel support requires
protocol evidence and upstream review. Controller firmware and motherboard
power behavior need real hardware tests. See the [roadmap](roadmap.md)
for planned work.
