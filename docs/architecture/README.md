# PudgyPad internals

PudgyPad’s browser app, CLI and optional Decky plugin share the Python
core in `src/button_buddy`. Keep hardware decisions and service behavior in
the core. Interfaces collect user choices and display results.

The [browser service](../development/browser-service.md) manages transport
and process lifetime. See the [browser API](../development/browser-api.md)
for setup and desktop actions and the [companion API](../development/companion-api.md)
for Decky’s JSON contract.

## Events and actions

| Event or request | Owner | Action and boundary |
| --- | --- | --- |
| [Pair and configure PC Bluetooth](../user-guide.md#bluetooth-and-missing-tools) | `BluetoothPanel`, `Wizard.tsx` → `browser_api.py` → `bluetooth.py` | The local service uses BlueZ for confirmed radio power-on, requested discovery and confirmed pairing. `_bluetooth_wake()` checks the connected gamepad’s radio and address and verifies `Device1.WakeAllowed`. The radio’s USB policy has a separate review. |
| Review, apply or undo USB wake | `web/src/Wizard.tsx` → `browser_api.py` → `wake.py`, `wake_helper.py` | `reviewWake` requests `wake_preview`. Only confirmation requests `wake_apply`. See the [API contract](../development/browser-api.md#mutations), `tests/test_browser_api.py` for stale plans and readback, and `tests/test_usb_wake.py` for shared hubs and rollback. [Physical results](../hardware-notes.md#usb-wake-observations) are separate. |
| Review or apply automatic setup | `quicksetup.py` | Check prerequisites and the chosen receiver; apply the reviewed plan, verify it and preserve explicit choices. Own setup rollback and login-repair enrollment. |
| Check [firmware](../user-guide.md#check-firmware) | `FirmwarePanel` → `browser_api.dispatch` → `firmware.check` | Read the linked device only on request. Require a unique, stable USB match for the 8BitDo fwupd plugin or read the standard Bluetooth firmware characteristic. External links open separately. No release catalog, downloads or firmware writes. |
| Apply or remove a [Pro 3 layout](../controllers/pro3.md) | `Wizard.tsx` → `browser_api._pro3()` → `pro3.apply()` | After review, manage one user service per USB port. While the virtual pad is available, `pro3_input.run()` grabs the matching gamepad. `pro3._action()` handles Home, Home + B and Home + X while Linux is awake. See `tests/test_pro3.py` and `tests/test_pro3_input.py`. |
| First standalone Xbox/Guide/Home tap with the standard watcher | `reconnect.py`, `guide_button.py` | The controller watcher requests one successful DPMS refresh per matching gamepad connection. It observes physical input without grabbing it; Steam can see the tap too. |
| Controller reconnects, when selected | `reconnect.py` | The same watcher service uses the alternative connection trigger, with settling and cooldown. It does not run a second watcher beside the Xbox/Guide/Home trigger. |
| Linux resumes | `session.py`, `controller_wake.py` | The user service watches logind. With no launch opt-ins it keeps the saved routine. With opt-ins, `prepare()` snapshots Linux inputs on sleep and `match()` waits for one new stable gamepad after real suspension. The active local desktop gets a DPMS refresh where available and one Big Picture request. |
| Held gamepad shortcut | `pad_shortcuts.py`, `guide_button.py` | The same listener observes selected Linux joysticks without grabbing them. It drops queued holds on sleep and rechecks the linked device, profile and active session before dispatch. |
| Test saved resume routine | `session.resume()` | Run saved actions immediately. This is an explicit action and can affect displays; it is not a status check. |
| [Console setup](../quick-setup.md#console-settings) | `ConsoleSetup.tsx` → `browser_api._console()` → `console_setup.py`, `console_steam.py` | Review each desktop preference separately. XDG Autostart launches Steam directly at sign-in. KDE handles automatic login. No enrollment in login repair. See `tests/test_console_setup.py` and `tests/test_console_steam.py`. |
| [Plex in Big Picture](../user-guide.md#plex-in-big-picture) | `PlexSetup.tsx` → `browser_api._plex()` → `plex.py` | Review the Flatpak, native Steam account and stopped client before changes. `plex_shortcut.py` preserves unrelated binary entries, `plex_art.py` fills missing artwork locally and `plex_layout.py` offers templates for manual activation. See `tests/test_plex*.py` and `web/e2e/plex-setup.spec.ts`. No resume or login actions. |
| Graphical desktop login or Restore saved setup | `startup.py` | Check and restore saved preferences, managed services and the shortcut. Do not launch Steam or refresh the TV during repair. |
| [Quiver layouts](../user-guide.md#quiver-layouts) | `QuiverLayout.tsx` → `quiver-input.ts` → `quiver.layout()` | The read-only `quiver_layout` request checks the project and Linux input capabilities. Direct Bluetooth uses the hid-nintendo button order. Only xpad needs browser calibration with `N64Reader`. Neither path pairs a device or checks wake. Only the player saves flags in Quiver. See `tests/test_quiver.py`, `web/tests/quiver-input.test.ts` and `web/e2e/quiver.spec.ts`. |
| [Prepare Guide + X](../user-guide.md#repeat-the-refresh-with-xboxguidehome--x) | `ShortcutTools` → `browser_api.py` → `shortcut.prepare()` | Register or verify the Plasma shortcut before asking Steam to preview the fixed community layout (default key only) or open settings. Steam owns the layout and requires the user to apply it. See `tests/test_shortcut.py` and `tests/test_browser_api.py`. |
| Manual refresh gesture | `shortcut.py`, `pro3._action()`, `pad_shortcuts._perform()` → `cec.manual_refresh()` | The managed Plasma shortcut, Pro 3 Home + X and held refresh use DPMS by default. [HDMI Slap](../hdmi-cec.md) replaces that action with one Active Source request. A failed request leaves display power alone. The Steam Input mapping stays user-managed. |
| Direct screen test | `display.dpms_refresh()` | The display command and test controls retain the two-second refresh regardless of CEC settings. |
| Open Steam Big Picture | `steam.launch_now()` | Open the selected client now without rewriting saved resume preferences. |
| System or optional Decky check | `doctor.py`, `dependencies.py`, `decky.py` | Read local readiness and installation evidence. The browser checks Decky on request, separately from package checks. Package installation remains a reviewed action. |

Controller connection, PC wake, display recovery and Steam requests are distinct events. The app runs after Linux is awake; USB wake depends on firmware and the device path. Automatic setup recognizes the existing `steam-bigpicture` hook and avoids adding a duplicate Steam request. Keep the saved display choice explicit so a controller trigger and resume action do not unexpectedly produce two refreshes.

A paired sleep signal and at least half a second of suspended time must precede a controller launch. The clock check rejects canceled requests. Input must appear within 15 seconds of resume and settle for one second. The saved delay is a minimum before acting. A USB match uses the physical port and device ID. Direct Bluetooth checks the input address and the BlueZ connection on the saved radio. Reconnect timing cannot establish the source of wake. A matching automatic reconnect watcher defers to the listener. Explicit actions and standalone taps are independent. See `tests/test_controller_wake.py` and `tests/test_pad_shortcuts.py`.

## Shared responsibilities

| Layer | Owner | Boundary |
| --- | --- | --- |
| Entry points | `cli.py`, `web/`, `api.py`, `plugins/decky/` | Route to shared operations. The browser owns view state. API status reuses facts within one request. Decky shares the host’s listeners. |
| Browser lifetime | `browser_launch.py`, `web_service.py`, `browser_api.py` | Private loopback transport, normal-user service, fresh action reviews and one mutation worker. An open browser tab does not own the operation process. |
| Operation recovery | `operations.py` | Persist browser admission before acceptance, then running ownership and the full response. Discover outstanding work across browser origins; never replay an uncertain or merely admitted job. |
| Preferences | `config.py` | Validate settings and serialize edits. Preserve configuration keys, paths and explicit choices across browser, CLI and companion requests. |
| Login recovery | `startup.py` | Snapshot the working setup and track intentional app changes. Its saved copy is separate from current configuration and from service enablement. |
| Service probes | `systemd.py` | `unit_state()` returns bounded raw properties and distinguishes a missing unit from an unavailable manager. Each caller owns the policy for those facts. |
| Managed controller units | `reconnect.py` | `inspect_unit()` and `managed_receiver()` identify managed units. Modified or foreign units need manual review; setup and repair also check manager overrides. |
| Hardware | `usb.py`, `bluetooth.py`, `wake.py` | Inspect devices; load drivers, pair or change wake policy only through the corresponding requested action. |
| Steam client selection | `steam.py`, `process.py` | Resolve the running native or Flatpak client independently of the event source. Respect the saved preference about starting a closed client. |
| Display and shortcuts | `display.py`, `shortcut.py`, `desktop.py` | Own DPMS refresh, restore handling and the shared refresh lock; register and remove only managed shortcuts. |
| Dependency bootstrap | `dependencies.py`, `bin/dependencies` | Plan and install tools. The shell bootstrap works before Python is installed. |
| Hardware evidence | `compatibility.py`, `hardware.py` | Keep reviewed summaries and private field reports separate from hardware decisions. Unknown hardware stays unverified. |

For a serialized live change, `startup.track_change()` stages validated saved intent before the operation and publishes it after success. Read saved intent through `startup.read_profile()`. The frozen `V1_SETTINGS` set defines the required profile fields. Other preferences may be absent until explicitly saved. Do not rebuild a recovery profile from unrelated live-state drift.

The app's concise hardware table is generated from `compatibility.matrix()`. Detailed observations live in [hardware notes](../hardware-notes.md). See the [documentation maintenance map](../development/README.md#documentation-owners) before adding another explanation of an existing workflow.

### Manual HDMI input selection

`cec_edid.addresses()` reads connected HDMI display data without opening an adapter.
`cec.py` checks the USB identity and desktop access, then calls `cec_worker.py`
in an isolated system Python process with a deadline. Its no-argument probe
checks only the libCEC binding. Live sends use the display lock, the PC's
routing address and the recorder address assigned by libCEC. The setup
command asks for visual confirmation and a separate opt-in before saving
`cec.json` beside the main settings. No login repair or resume path sends CEC.
See `tests/test_cec.py`, `tests/test_cec_edid.py` and `tests/test_cec_worker.py`.

## Validation and compatibility

Run the host suite from the checkout.

```sh
python3 -B -m unittest discover -s tests
```

Keep a feature in one module until it needs separate responsibilities.
Test observable behavior before moving it. The shared staging script copies
Python packages with an `__init__.py` file. Distro package tests compare the
installed files with the checkout and run the installed CLI. Some tests need
a display. Physical controller, suspend and HDMI results need
[field validation](../releases.md#field-validation).

The browser workflow checks TypeScript, transport recovery, reproducible bundled
assets, Chromium/Firefox flows and a real systemd user service in an isolated
test home. The required package bundle depends on this workflow. Installed
packages include the interface and verified HTTP dependency. Only developers
need the browser build tools.

Use `pudgypad` in installed command examples. Preserve package IDs, launcher
paths, configuration keys and systemd unit names. Keep login repair limited
to the settings and services the user chose to manage.
