<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Button Buddy ’95 release plan

This page owns release acceptance, field validation and rollback. Planned features live in the [roadmap](roadmap.md); completed changes live in the [changelog](../CHANGELOG.md). The [historical milestone table](#historical-preview-milestones) is retained below for context.

Each fixed version tag is a separately installable source checkpoint. Use a versioned release for native packages or follow the [nightly channel](release-channels.md) for development snapshots. The moving `stable-latest` and `nightly-latest` aliases select fixed releases; they are not rollback checkpoints. Until physical compatibility is documented, candidates remain preview releases. GitHub builds and reports from real hardware are separate sources of evidence.

The [configuration guide](configurations.md) distinguishes candidate setups, automated checks and community hardware reports. The validation targets below are work still to do, not a list of configurations already tested.

## Current feature preview — 0.32.0

Host 0.32.0 provides a [single-device setup wizard](https://github.com/SHRIVES93/button-buddy-95/blob/v0.32.0/docs/user-guide.md#first-setup),
with the unchanged optional Decky plugin 0.1.0 and API 1. The
[v0.32.0 release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.32.0)
records publication status and the fixed packaged build. Home keeps the chosen
device through reviewed wake and TV/Steam actions, then records your answers
to the physical checks for this app session. Those answers are not formal
field evidence or an automatic stable acceptance decision.

Verify the actual administrator prompts, identical receivers on different
ports, Bluetooth adapter mapping, unplug/replacement, retries, changed settings,
service recovery, replug/reboot persistence and controller navigation. Check
the enlarged selection, action, question and guidance controls from the couch.
Record controller wake, Steam input, the controller TV trigger, resumed picture
and audio separately with the exact build and configuration. Stable selection
requires this version's own evidence against the field criteria below.

The v0.31.1 maintenance preview and earlier fixed releases retain their tags
and files. This preview does not submit or validate the Decky or Armada stores.

## Earlier maintenance preview — 0.31.1

Host 0.31.1 improves the [guided adapter and USB wake flow](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.1/docs/user-guide.md#first-setup)
and [desktop scaling](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.1/docs/user-guide.md#reading-from-the-couch), with the unchanged
optional Decky plugin 0.1.0 and API 1. Use the fixed
[v0.31.1 release](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.31.1)
when testing these fixes. In Home, choose the adapter and use the guided action
to enable wake and remember it. Setup verifies the resulting policy before
continuing. Manual on/off and restoration remain in Customize.

Record actual administrator prompts, separate devices with the same USB ID,
on/off persistence after replug and reboot, shared hubs, restoration and couch
readability, including table headings, dropdowns and help. Physical wake, input,
picture and audio remain separate outcomes. Automated GUI and package checks
do not establish those hardware results.

This maintenance release remains a preview. The v0.31.0 feature preview and
earlier v0.30.1 candidate retain their tags and files; acceptance of either
would apply only to that build. A stable selection of v0.31.1 needs its own
exact-build evidence against the field criteria below.

## Earlier stable candidate — 0.30.1

Host 0.30.1 pairs with the optional Decky plugin 0.1.0 and host API 1. This version is prepared as a stable candidate: follow the [acceptance checklist](release-acceptance-0.30.1.md) and record results against its exact packaged commit. Preparing the candidate does not establish new hardware results or add application features. Publish it as a GitHub prerelease and retain that classification until the required evidence and release review are complete. The [v0.30.1 release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.1) records its current publication status.

Stable selection is permitted for a `0.x` release after these acceptance requirements are met; it does not require a change to `1.0.0`. Keep product maturity, release-channel selection and individual feature validation distinct. The optional Decky companion remains experimental, and Steam Deck Gaming Mode, Armada and other untested configurations remain unverified. Use the [manual Decky guide](decky.md) for its separate validation. Existing hardware reports retain their original version scope.

The original [v0.30.0 preview](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.0) remains available with its original tag and files. It introduced host 0.30.0 and plugin 0.1.0; host v0.29.0 packages lack the required plugin command interface. See the [changelog](../CHANGELOG.md) for the application changes. Store listings remain separate submissions.

## Path to 1.0 — Bedtime Is Game Time

Select the exact candidate commit and repeat physical testing with its packaged build, including the first standalone Xbox/Guide/Home tap, subsequent Steam Guide behavior and the optional automatic trigger. Keep fixes and their regression tests separate. Run the [field checklist](hardware-notes.md#field-reports) using the packaged build, then record each result with the exact hardware, software versions and commit. Source changes after a release tag need their own validation even when VERSION has not changed. The original scripts provide useful context but do not establish results for this build.

| Milestone | Evidence needed | Current status |
| --- | --- | --- |
| 1.0.0-rc.1 | Review two suspend cycles on the reference CachyOS and Plasma system. Record controller connection, a journal-confirmed wake source, Xbox/Guide/Home + X, audio and the number of Big Picture requests separately. Test the upgrade and recovery path using the existing personal shortcut. | Awaiting physical trials |
| 1.0.0 | Repeat the field validation below on the candidate. Document tested desktop and hardware combinations, known limits, unverified combinations, reported regressions and their resolutions. Verify the published files against the tested commit. | Awaiting a tested candidate |

A confirmed failure to wake from a particular receiver is a useful result. Keep that configuration marked unsupported for hardware wake, document [Wake-on-LAN](wake-on-lan.md) as a fallback and evaluate TV recovery after the PC resumes. Never infer wake support from a vibration or receiver light.

## Rolling back

If you created a new TV shortcut in Button Buddy ’95, remove it from the wizard before downgrading to 0.9.0. The older wizard only recognizes its original launcher name.

Before reverting to a release without the wizard, [remove the shortcut](display.md#remove-the-shortcut) that the wizard installed. Existing personal shortcuts are independent of the wizard.

For versions before 0.8.0, back up your settings and remove the entire `REFRESH_DISPLAY_DPMS` assignment if present. Older releases reject unknown keys even when set to zero.

Run the current uninstall script before reinstalling a previous source tag. Back up the settings file displayed by `8bitdo-linux config`. If reverting to a version earlier than 0.5.0, move the newer settings file aside before installation. That version lacks `WAKE_DISPLAY` and requires a concrete `KSCREEN_RETURN_MODE`. Reapply only supported settings. Undo any persistent USB policy before switching to a release without the wake tool.

## Field validation

Before promoting a build as stable, record the following outcomes with the distribution, desktop, controller model, firmware, mode and connection type. Report unavailable hardware as unverified.

For 0.30.1, use the [acceptance checklist](release-acceptance-0.30.1.md) to record the reference CachyOS/Plasma/native Steam results and the limits of that evidence. It applies this checklist to one exact candidate; it does not turn untested configurations into confirmed support. Record later acceptance evidence separately without rebuilding or moving the candidate's fixed tag.

- On CachyOS Plasma Wayland, Ubuntu GNOME and Fedora, install as a user, sign in again, suspend and resume twice, then upgrade and remove. Check that one event triggers one action, that the user’s settings survive, and that Steam stays running after stopping the listener.
- With Steam native, Steam Flatpak and Steam absent, check Big Picture requests and journal diagnostics. Compare receiver reconnect with an actual system wake recorded in the journal.
- Cover USB, a 2.4 GHz receiver, a previously paired Bluetooth device, a first pairing and an absent controller. Record driver, input and wake independently. Check opt-in settings after replug and reboot, then undo them.
- On Plasma, record the output mode before and after a change. Include a disconnected display, multiple displays, a non-60 Hz mode, and an interrupted restore. Disconnect affected audio equipment before experimenting with HDMI modes.
- Check the two-second DPMS refresh separately from resolution changes. Confirm every screen comes back, the TV shows a picture, audio resumes normally and each wake sends at most one Big Picture request.
- Test the wizard with an unused key and an occupied key. Confirm the working keyboard and Xbox/Guide/Home + X mappings after signing out and back in. Check that removing the shortcut leaves personal scripts and Steam layouts intact.

## Release boundaries

A user utility can request the Linux drivers already available on a system. New kernel support for unrecognized devices needs protocol evidence and upstream review. Controller firmware and motherboard power behavior remain hardware dependent. External store listings require maintainer accounts and separate submissions. See the [publishing guide](publishing.md).

## Historical preview milestones

These rows record the original scope of earlier previews. Use the [current user guide](user-guide.md) for current controls; older release guides describe the interfaces shipped at their tags.

<details>
<summary>Preview milestones from 0.1.0 through 0.29.0</summary>

| Version | User outcome | Implementation and acceptance criteria |
| --- | --- | --- |
| 0.1.0 | Return to Steam after resume | Repair executable permissions and the user unit. Read settings as data, keep users’ existing files, use a targeted logind subscription, launch Big Picture through native or Flatpak Steam, and expose status and a manual action. An upgrade restarts the listener and removal preserves settings. |
| 0.2.0 | Identify the controller | Inspect sysfs for USB IDs, drivers, input nodes and upstream wake attributes. Offer JSON output and a narrowly scoped way to load an existing xpad module. Distinguish detection, usable input and wake capability. |
| 0.3.0 | Connect a controller | Document wired, receiver and Bluetooth modes by model. Offer BlueZ discovery, explicit pairing, reconnection and optional trust, preserving existing bonds. |
| 0.4.0 | Enable wake on supported hardware | Preview the selected receiver and optionally its parent hubs. Apply temporary or persistent settings only by request. Give users a way to undo changes. Treat missing wake support as a hardware limitation. |
| 0.5.0 | Recover a blank screen | Add a KDE output and mode listing, a DPMS wake option, and an opt-in cycle with output checks, an audio warning and restoration of the original mode. Provide manual commands for a desktop or Steam Input shortcut. |
| 0.6.0 | Configure from the desktop | Install an application launcher and the project icon. Give users a graphical way to inspect controllers, manage Bluetooth connections, change resume options and view service health. Keep the command line available without a GUI. |
| 0.7.0 | Install a packaged release | Ship a source archive and Arch, Debian and RPM builds with checksums. Make package activation explicit per user. Document the path to distribution repositories and limitations of sandboxed formats. |
| 0.8.0 | Refresh a TV without changing resolution | Reproduce the two-second Plasma DPMS shortcut on demand or after resume. Default to preview for the manual command. Test recovery from interruption and alert users to an existing Big Picture hook. |
| 0.9.0 | Set up Xbox/Guide/Home + X from the desktop | Check for conflicts, register a user shortcut in Plasma 6, or keep the existing TV script. Guide the user through Steam Input and separate keyboard and controller tests. Verify the binding after a shortcut service restart and provide removal. |
| 0.10.0 | Find Button Buddy ’95 in the applications menu | Introduce the 8BitDo Linux Dads mascot and new app name. Preserve package IDs, service names, settings and TV shortcuts from 0.9.0. |
| 0.11.0 | [Install missing dependencies](dependencies.md) in one pass | Check desktop, Bluetooth, USB and Plasma tools before the home install. Fetch missing packages through pacman, APT or DNF and verify the results. Offer repairs in the app and CLI, an offline path and optional Steam installation. |
| 0.11.1 | Installer safeguards | Reject conflicting feature flags before downloading packages and complete the history index. |
| 0.12.0 | Modular desktop | Share Python package staging, split the desktop panels and separate Steam selection from the session listener. |
| 0.13.0 | Command compatibility | Introduce button-buddy and the io.github.SHRIVES93.ButtonBuddy application ID while preserving 8bitdo-linux. |
| 0.14.0 | Guided setup | Walk through dependencies, controller connection, TV recovery and Steam with a skippable Setup tab. |
| 0.15.0 | Compatibility checks | Check desktop support, receiver input and duplicate Steam hooks in Setup or with button-buddy doctor. |
| 0.16.0 | Portable setup | Offer an x86-64 AppImage installer and a separate Wayland Flatpak checklist for use with the host utility. |
| 0.17.0 | Home upgrade recovery | Stage home updates, back up settings and recover the previous installation if activation fails. |
| 0.18.0 | Hardware field reports | Create and validate private two-cycle reports that distinguish receiver connection, PC wake, TV recovery and audio. |
| 0.19.0 | Controller reconnect refresh | Optionally refresh the TV when a selected physical 8BitDo gamepad reconnects, with a login service and explicit desktop controls. |
| 0.20.0 | [Quick setup](quick-setup.md) | Preview and verify a one-click USB reconnect setup on Plasma Wayland. Keep manual and Bluetooth choices in Advanced. |
| 0.21.0 | [Xbox/Guide/Home button TV refresh](reconnect.md) | Connect, tap Xbox/Guide/Home once and verify a single TV refresh. Preserve the automatic trigger as an alternative. |
| 0.22.0 | Back to Gaming | Lead with automatic setup and organize the guides by task. |
| 0.23.0 | Dad Mode | Open automatic setup on Home, review prerequisites and keep manual options in Customize. |
| 0.24.0 | Make It Yours | Keep explicit triggers and display settings during repair. |
| 0.25.0 | Couch Commander | Launch Big Picture now and test suspend on request. |
| 0.26.0 | Have You Tried Turning It Off? | Recommend repairs using local checks. |
| 0.27.0 | Extended Family | Check field observations and create private drafts. |
| 0.28.0 | Saved Game | [Restore settings at desktop login](customization/settings.md#repair-settings-at-login) without replaying Steam or display actions. |
| 0.29.0 | Player’s Guide | [Open offline, screen-specific help](user-guide.md#find-a-screen) with F1 and jump to the relevant controls. |

</details>
