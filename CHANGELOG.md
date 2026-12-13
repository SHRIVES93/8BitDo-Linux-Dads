# Button Buddy ’95 changes

## Unreleased — Big Picture companion

An optional Decky plugin exposes common Button Buddy controls inside Steam Big Picture while retaining the full desktop application. Both interfaces use the installed core and shared settings; loading or removing the plugin does not own the background services. The preview includes a versioned local command interface, controller-friendly status and settings, confirmed TV recovery, login repair and desktop launching. A reproducible plugin ZIP and checksum are tested before the existing source build gate. Physical controller and Steam session validation is still required; see the [Decky guide](docs/decky.md).

The source preview also adds an **Optional: Steam Big Picture / Decky** prerequisite section. It checks Loader service status and Button Buddy plugin files, shows the plugin version when available, and links to installation and recovery guidance. **Check Decky again**, `button-buddy deps --check --with-decky`, Troubleshoot and doctor share the read-only report. Missing Decky does not block core setup or package checks, and the checker does not install or restart anything. Confirm the Decky tab and plugin in Steam separately; see [check results and limits](docs/decky.md#check-decky-from-the-desktop).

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
