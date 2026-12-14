# Steam shortcut preparation

## Problem

The browser's "Finish the Xbox + X mapping in Steam" step did not explain why
the optional mapping was useful or what skipping it preserved. Desktop shortcut
registration and opening Steam were separate actions, and generic instructions
made it easy to miss an already installed alternate keyboard shortcut.

The requested fully automatic Steam binding change also needed a feasibility
check: knowing the USB receiver does not identify Steam's selected account,
global Guide layout, current X binding or configuration revision.

## Decision

Explain that Xbox + X provides a repeatable manual refresh while the controller
stays connected. Keep the first standalone Xbox tap as the default receiver
behavior. Describe the awake-PC requirement and the distinction between display
refresh, PC wake and TV input selection.

Add one reviewed preparation action that registers or reuses the selected owned
Plasma shortcut and then requests Steam settings through the existing native or
Flatpak launcher selection. Keep the installed key authoritative in the review,
remaining Steam instructions and retries. A Steam request that cannot be
confirmed leaves the verified desktop shortcut installed and reports the partial
result; the same operation receipt is not replayed.

Confirmed shortcut mutations also reset the wizard's current test answers and
saved flag. Inspecting or canceling the review keeps them intact. Returning from
Steam must not make an older saved observation appear current after setup changes.

The Steam assignment remains an explicit user step. The current public
[ISteamInput interface](https://partner.steamgames.com/doc/api/ISteamInput)
and all 48 public methods in Valve's
[SDK 1.65 header](https://github.com/ValveSoftware/Proton/blob/proton_11.0/lsteamclient/steamworks_sdk_165/isteaminput.h)
provide no supported method for editing one binding in the existing global Guide
layout. ShowBindingPanel opens an editor; SetInputActionManifestFilePath describes
the calling game's actions. Valve's
[configuration guidance](https://partner.steamgames.com/doc/features/steam_controller/steam_input_gamepad_emulation_bestpractices)
describes account/app/controller-specific selections and whole-configuration
preview links, not a merge-one-binding transaction. This does not establish that
private client automation is impossible; it explains why this change does not
claim a reliable automatic Steam mapping implementation.

## Affected paths

`shortcut.prepare`, the browser API's `shortcut_prepare` mutation, the browser
shortcut panel, wizard trial callback and shipped bundle, shortcut/API/browser regressions, the
canonical optional-shortcut user guide and the browser API contract.

## Constraints

Preserve existing shortcut ownership, conflict checks, registration verification,
normal-user and active-desktop guards, selected-target validation and durable
operation receipts. A preparation failure must not request Steam. An unconfirmed
Steam request must not remove the successfully registered shortcut or cause an
automatic retry. Opening settings does not establish a visible Steam window,
saved controller mapping, player order or successful hardware test.

Steam Input files and existing Steam bindings remain user-managed. Do not add
private client APIs, replace a whole Guide layout, infer a Steam account from a
USB connection or synthesize UI keystrokes. No display refresh runs as part of
preparing the shortcut. Native/Flatpak client selection and support boundaries
remain shared with the existing launcher. This is a setup-flow improvement, not
a stable release promotion or new release artwork.

## Verification

The full local host suite passed on Python 3.12.16: 777 tests collected with 58
environment-dependent skips. Targeted runs passed 82 browser tests, 16 shortcut
tests and two documentation-link checks. New regressions cover alternate keys,
conflicts and registration rollback before requesting Steam, launch timeouts,
same-key reuse, partial-result replay and deliberate retry, permission and
target guards, and the absence of inferred controller success.

`npm run check`, all 23 client/navigation tests, `npm run build`, formatting and
`git diff --check` passed. Hosted Chromium/Firefox tests exercise review/cancel,
compact setup with an existing alternate key, a conflict after review, an
unconfirmed Steam request with deliberate retry, and stale saved wizard answers.
The successful preparation case captures the panel and a narrow screen at 200%
zoom for review. The local environment has no usable Chromium or Playwright
Firefox installation; hosted execution is required before merge. Physical Steam assignment,
RDP, controller, television and audio behavior require user field testing; the
browser fixtures do not establish those outcomes.
