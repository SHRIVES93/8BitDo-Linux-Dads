# Button Buddy ’95 changes

## Unreleased

- Offer a copyable AI starting prompt for hardware-specific Wake-on-LAN
  research in the browser, native app and docs. Add private manual system
  capability drafts for separate network wake, USB power/wake and HDMI-CEC
  results, with the configuration changes needed. Document a compatible
  physical remote power button as an alternative for a PC in another room.
  These are research and contribution tools; no wake result is inferred or
  hardware configuration automatically changed.
- Open the full app in the user's browser through the existing launcher. Bundle
  the offline interface, controller photos and verified HTTP server; users do
  not need Node.js. Keep Python hardware behavior, installed settings and the
  optional `gui --native` fallback.
- Review and apply controller setup, wake policies, Bluetooth, settings,
  shortcuts, Steam handoff and recovery in the browser. Keep exact connections,
  settings revisions, administrator prompts and explicit display/suspend
  confirmations. Save hardware test answers only when the user records them.
- Keep actions alive independently of tabs and discover their saved outcomes
  across service restarts, changed ports and browsers. Persist admission before
  acceptance, retain durable results and never replay an uncertain request.
- Start the browser interface at TV size with keyboard/gamepad navigation,
  adjustable sizing, local help and selected-device diagnostic downloads.
  Gate package delivery on reproducible frontend builds, browser flows and the
  actual systemd user-service lifecycle; physical acceptance remains separate.
- Check motherboard/system and BIOS details automatically for documented USB
  power-on after shutdown. Home and Customize show supported, explicitly
  unsupported or unknown manufacturer evidence separately from Linux wake
  policy and the selected receiver's unverified result. Expand the guidance
  for available firmware steps and an optional physical test. The offline
  check is also available through `hardware power-on` and `doctor`; it does
  not change firmware, request administrator access or shut down the PC.

## 0.32.0 — Choose it, set it up, try it

**Preview release.** Home keeps one chosen device through setup, performs
the supported actions in the app and asks what actually worked. This version
pairs **host 0.32.0**, the unchanged optional **Decky plugin 0.1.0**, and
**host API 1**.

- Choose your controller or adapter once. The TV step displays that same
  device and offers **Apply recommended setup**. It reviews and performs
  supported dependency, driver, TV/Steam service and login repair actions,
  then verifies the result before moving to testing. No terminal preview
  needs to be copied for the normal setup flow.
- **Guided setup** in Customize carries an explicitly selected device into
  Home. Missing devices, replacements, changed USB paths and unsupported
  adapters do not cause setup to switch to another connected receiver.
- The test guide asks about controller input, its TV trigger while awake,
  controller wake, picture after resume and sound after resume. Choose
  **Yes, it worked**, **No, it didn't** or **Not tested**; failed checks show
  next steps, and answers can be corrected. These session observations reset
  when the selected setup changes and never become automatic hardware claims.
- A saved, unchanged controller service can have its missing desktop
  registration repaired within the reviewed plan. Recovery refuses to stop
  or replace a service customized while setup is running.
- Existing scaling applies to the new controls. CI captures the selected
  device, recommended action, answer controls and recovery guidance at 100%,
  TV size, 200% and 400% without issuing hardware commands.
- Dropdowns keep their enlarged text on screen by limiting visible rows to
  the available space. Longer lists scroll without losing the chosen item.

Administrator prompts, physical controller wake, TV/audio recovery and
replug/reboot persistence still need testing with this exact build. Firmware
settings, controller modes and optional Steam Input mappings remain physical
or external configuration steps. The broader device inventory does not extend
the automatic TV watcher beyond its existing supported input path. This
preview uses text release notes; earlier fixed releases retain their files.

## 0.31.1 — Readable setup

**Available in preview.** This patch fixes scaling gaps and makes the existing
USB wake wizard actionable. It pairs **host 0.31.1**, the unchanged optional
**Decky plugin 0.1.0**, and **host API 1**.

- Table headings scale with their rows and columns. The centralized zoom
  manager also covers spacing, themed controls, text tags, images and controls
  created later. The F1 guide follows the app's zoom, and scrollable views keep
  enlarged controls reachable while preserving form state.
- Home explains a disabled wake setting and asks you to choose an adapter.
  **Use this adapter and enable wake** enables that selected USB device and
  its editable external hubs, saves the policy across restart and verifies the
  observed result before continuing. Selecting a row alone makes no changes.
  Failure, cancellation and unsupported devices retain actionable guidance.
- Connected Bluetooth controller rows lead to their USB adapter only when the
  system exposes an unambiguous physical mapping. Manual on/off, temporary
  choices and restoration remain under **Customize → USB & receiver**.
- CI retains real Tk screenshots as review evidence, kept separate from
  downloadable release packages. Tests and synthetic screenshots do not
  establish physical controller, firmware or couch-readability results.

System authentication prompts and operating-system window decorations follow
desktop settings. USB wake still requires compatible hardware and firmware;
root hubs and PCI hosts remain diagnostic only. This maintenance preview uses
text release notes. Existing release tags, packages and graphics remain unchanged.

## 0.31.0 — Setup from the couch

**Available in preview.** Home now guides you through **Devices → USB wake →
TV & Steam → Test & finish**, with the controls in the guide itself. The
desktop starts maximized in TV mode and supports keyboard zoom. This release
pairs **host 0.31.0**, the unchanged **Decky plugin 0.1.0**, and **host API 1**.

- See detected USB gamepads, known receivers, USB Bluetooth adapters and
  connected Bluetooth controllers together. Identical receivers remain
  separate by port. Use the explicit all-USB view for unfamiliar receivers;
  unrelated USB devices and hubs are not called controllers.
- Turn a selected device's USB wake on or off, remember the choice after
  restart, save an existing state or restore its original settings. Include
  external hubs explicitly. Shared hub requirements survive turning one
  controller off; root hubs and host controllers remain observe-only.
- The operating system handles administrator authentication. A small
  root-owned helper validates and applies each transaction, preserves rollback
  information and handles interrupted changes. Native packages include it;
  home/AppImage installations can request an additional first-use approval.
  Existing canonical wake records remain readable and can be updated.
- Optional TV/Steam setup and the existing Xbox + X shortcut stay within the
  guided flow. The broader inventory does not extend the 8BitDo TV watcher to
  every controller. Finishing the guide makes no physical test claim.
- **Ctrl+Shift+plus** enlarges the main desktop window, **Ctrl+minus** reduces
  it, and **Ctrl+0** restores the initial TV size. The percentage button
  switches to desktop sizing. These changes last for the current session.

The [user guide](docs/user-guide.md), F1 help and [wake reference](docs/wake.md)
follow the new flow. The release includes an overview and separate guided-wake
and TV-mode infographics. Real administrator dialogs, hardware wake,
reconnect/reboot persistence and couch readability still need testing on the
packaged build. The Decky companion remains experimental; Armada and the
official Decky marketplace remain separate validation and submission work.
The published v0.30.0 and v0.30.1 releases keep their original tags and files.

## 0.30.1 — A candidate for the couch

**Stable candidate; initially available in preview.** This patch release prepares a consistent package for the [candidate acceptance pass](docs/release-acceptance-0.30.1.md). It pairs **host 0.30.1**, the unchanged **Decky plugin 0.1.0**, and **host API 1**. There are no new application features or changes to controller, display, service or plugin behavior. The [release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.1) records the current classification and the exact published build.

- The packaged guides explain stable and nightly selection, same-release host/plugin pairing, and the reference-system acceptance steps. Stable selection requires recorded candidate-specific results; other configurations retain their existing evidence and limits.
- The channel publisher reuses verified artifacts for one main commit. Its artifact-download transport uses the correct GitHub media type, with bounded diagnostics that redact credentials and download URLs.
- A candidate overview and a staged stable overview are committed before tagging. Only the candidate overview is used initially. After acceptance, release notes can select the already-tagged stable artwork while every software asset, checksum and version tag stays fixed.

The optional Decky companion remains **experimental**. Physical candidate validation is pending; SteamOS Gaming Mode and Armada remain unverified. The v0.30.0 preview remains available unchanged. Any software correction after v0.30.1 is published needs a new version.

## 0.30.0 — Big Picture companion

**Available in preview.** This release pairs the **Button Buddy host 0.30.0** with the optional **Decky plugin 0.1.0** for manual ZIP installation. Install the host from this release first; v0.29.0 packages do not include the command interface required by the plugin. [Release downloads](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.0) include the matching host packages, plugin ZIP and checksums.

An optional Decky plugin exposes common Button Buddy controls inside Steam Big Picture while retaining the full desktop application. Both interfaces use the installed core and shared settings; loading or removing the plugin does not own the background services. The preview includes a versioned local command interface, controller-friendly status and settings, TV refresh after confirmation, login repair and desktop launching. A reproducible plugin ZIP and checksum are tested alongside the host build, and both must pass before the required release bundle succeeds. Physical controller and Steam session validation is still required; see the [Decky guide](docs/decky.md).

The preview also adds **Optional: Button Buddy in Steam** under **Troubleshoot → System checks**. **Check Decky** inspects Loader service status and Button Buddy plugin files, shows the plugin version when available, and links to installation and recovery guidance. It shares the read-only report with `button-buddy deps --check --with-decky` and doctor. Ordinary desktop/package checks do not wait for a Decky scan. Missing Decky does not block core setup, and the checker does not install or restart anything. Confirm the Decky tab and plugin in Steam separately; see [check results and limits](docs/decky.md#check-decky-from-the-desktop).

### Consolidation and maintenance

- Home is the single automatic setup path. Individual controls remain in Customize, with offline F1 help; the duplicate step-by-step wizard is removed.
- After resume contains its settings, enable switch, status and explicit test action. Recovery owns saving and restoring a working setup. Controller refresh uses one trigger selector with a separate turn-off action that works when the controller is disconnected.
- Troubleshoot keeps Overview and System checks in one navigation structure. Optional Decky checks preserve the independent package plan.
- The [user guide](docs/user-guide.md) owns the player journey, with separate instructions for what setup changes and advanced behavior. The hardware summary is generated from the app's catalog, and active documentation links and installed copies are checked.
- The [copy-only Flatpak checklist is retired](docs/flatpak.md). Native packages, Setup AppImage, and both native and Flatpak Steam remain supported.
- Shared service observations consistently distinguish missing services from unavailable status. Managed controller units use one inspection path and preserve custom edits for manual review.
- Manual resume tests use the reviewed settings snapshot, even when another interface saves changes during confirmation.
- Login repair validates and stages saved intent before live changes, reports partial success accurately, and preserves older profiles when supported settings are added. New settings join saved intent only when explicitly saved.

This is a direct GitHub preview. The Decky plugin has not been submitted to the official Plugin Store or Armada Store. CachyOS with Plasma Wayland and native Steam Big Picture is the first validation target; physical Decky, controller, suspend/resume and TV trials are still pending. Steam Deck Gaming Mode, Armada, other desktops and Flatpak Steam require separate plugin validation. Existing hardware observations apply only to their recorded builds and configurations.

## 0.29.0 — Player’s Guide

Choose **User guide** or press **F1** in the desktop app for offline help with the current screen. Browse all eight topics and open the controls you need without leaving the app.

## 0.28.0 — Saved Game

Automatic setup can now restore preferences, enabled services and the managed Plasma shortcut at desktop login. Existing users can choose **Customize → Service → Save for login**. Repair backs up changed preferences, respects explicit opt-outs and leaves HDMI mode switches for review.

## 0.27.0 — Extended Family

Look up reviewed USB observations from the desktop or with button-buddy hardware list. Create private two-cycle reports from Troubleshoot and choose what to share.

## 0.26.0 — Have You Tried Turning It Off?

Run local checks, see watcher and listener health separately and open the recommended repair screens. Tests and package changes still need your approval.

## 0.25.0 — Couch Commander

Launch Steam Big Picture on demand without changing login preferences. See receiver wake advice and optionally try suspend after confirmation.

## 0.24.0 — Make It Yours

Keep explicit reconnect and display choices when rechecking setup. Reconfirm changed settings and review potentially noisy HDMI mode switches manually.

## 0.23.0 — Dad Mode

Open Home for automatic setup. Choose Customize for individual controls or Troubleshoot for a local health check. First-time graphical AppImage installs can review missing packages on the desktop.

## 0.22.0 — Back to Gaming

Start with the controller, then find installation, power, customization and troubleshooting guides by task.

## 0.21.0 — Xbox button TV refresh

Connect to the dongle, then tap Xbox by itself to refresh the TV once. Quick setup checks button support and can replace the old automatic watcher. Select **USB & receiver → Refresh on reconnect** to keep the automatic behavior. Steam bindings and USB wake settings stay unchanged.

## 0.20.0 — Quick setup

Review required packages, USB gamepad input, Plasma displays and login services in one place. Apply the listed changes with one click or choose Advanced for the existing walkthrough. The terminal equivalent is `button-buddy setup` followed by `button-buddy setup --apply`.

## 0.19.0 — Controller reconnect refresh

Optionally refresh the TV when a selected physical 8BitDo gamepad reconnects, with a login service and explicit desktop controls.

## 0.18.0 — Hardware field reports

Create and validate private two-cycle reports that distinguish receiver connection, PC wake, TV recovery and audio.

## 0.17.0 — Home upgrade recovery

Stage home updates, back up settings and recover the previous installation if activation fails.

## 0.16.0 — Portable setup

Offer an x86-64 AppImage installer and a separate Wayland Flatpak checklist for use with the host utility.

## 0.15.0 — Compatibility checks

Check desktop support, receiver input and duplicate Steam hooks in Setup or with button-buddy doctor.

## 0.14.0 — Guided setup

Walk through dependencies, controller connection, TV recovery and Steam with a skippable Setup tab.

## 0.13.0 — Command compatibility

Introduce button-buddy and the io.github.SHRIVES93.ButtonBuddy application ID while preserving 8bitdo-linux.

## 0.12.0 — Modular desktop

Share Python package staging, split the desktop panels and separate Steam selection from the session listener.

## 0.11.1 — Installer safeguards

Reject conflicting feature flags before downloading packages and complete the history index.
