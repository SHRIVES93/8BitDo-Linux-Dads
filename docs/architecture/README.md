# PudgyPad internals

The local browser app, command line, optional native fallback and Decky interface
use the Python package in `src/button_buddy`. Keep behavior in that core;
interfaces translate a user's request and display its result. The
[browser service](../development/browser-service.md) owns local transport and
process lifetime; its [action API](../development/browser-api.md) covers the full
application. The [companion API](../development/companion-api.md) retains the
JSON contract used by Decky. The TypeScript interface does not duplicate
hardware logic, and browser use does not require rewriting the core in Rust.

## Events and actions

| Event or request | Owner | Action and boundary |
| --- | --- | --- |
| Review, apply or undo USB wake | `web/src/Wizard.tsx` → `browser_api.py` → `wake.py`, `wake_helper.py` | `reviewWake` requests `wake_preview`. Only confirmation requests `wake_apply`. See the [API contract](../development/browser-api.md#mutations), `tests/test_browser_api.py` for stale plans and readback, and `tests/test_usb_wake.py` for shared hubs and rollback. [Physical results](../hardware-notes.md#usb-wake-observations) are separate. |
| Review or apply automatic setup | `quicksetup.py` | Check prerequisites and the chosen receiver; apply the reviewed plan, verify it and preserve explicit choices. Own setup rollback and login-repair enrollment. |
| First standalone Xbox/Guide/Home tap after connection | `reconnect.py`, `guide_button.py` | The controller watcher requests one successful DPMS refresh per matching gamepad connection. It observes physical input without grabbing it; Steam can see the tap too. |
| Controller reconnects, when selected | `reconnect.py` | The same watcher service uses the alternative connection trigger, with settling and cooldown. It does not run a second watcher beside the Xbox/Guide/Home trigger. |
| Linux resumes | `session.py` | The user service watches logind, waits the saved delay, checks the active graphical session, then runs the saved display action and Steam request. |
| Test resume actions now | `session.resume()` | Run saved actions immediately. This is an explicit action and can affect displays; it is not a status check. |
| Graphical desktop login or Repair now | `startup.py` | Check and restore saved preferences, managed services and the shortcut. Do not launch Steam or refresh the TV during repair. |
| Manual TV refresh or Xbox/Guide/Home + X | `display.py`, `shortcut.py` | The optional Plasma shortcut and explicit controls use the shared refresh implementation. The Steam Input mapping remains user-managed. |
| Launch Steam Big Picture now | `steam.launch_now()` | Open the selected client now without rewriting saved resume preferences. |
| System or optional Decky check | `doctor.py`, `dependencies.py`, `decky.py` | Read local readiness and installation evidence. The desktop's optional Decky scan is explicit and separate from package checks. Package installation remains a reviewed action. |

Controller connection, PC wake, display recovery and Steam requests are distinct events. The app runs after Linux is awake; USB wake depends on firmware and the device path. Automatic setup recognizes the existing `steam-bigpicture` hook and avoids adding a duplicate Steam request. Keep the saved display choice explicit so a controller trigger and resume action do not unexpectedly produce two refreshes.

## Shared responsibilities

| Layer | Owner | Boundary |
| --- | --- | --- |
| Entry points | `cli.py`, `web/`, `gui/`, `api.py`, `plugins/decky/` | Route to existing operations. The browser owns view state; the optional native interface keeps blocking commands on its worker and Tk updates on the main thread. API status reuses facts within one request. Decky does not add another listener. |
| Browser lifetime | `browser_launch.py`, `web_service.py`, `browser_api.py` | Private loopback transport, normal-user service, fresh action reviews and one mutation worker. An open browser tab does not own the operation process. |
| Operation recovery | `operations.py` | Persist browser admission before acceptance, then running ownership and the full response. Discover outstanding work across browser origins; never replay an uncertain or merely admitted job. |
| Preferences | `config.py` | Validate settings and serialize edits. Preserve configuration keys, paths and explicit choices across GUI, CLI and companion requests. |
| Login recovery | `startup.py` | Snapshot the working setup and track intentional app changes. Its saved copy is separate from current configuration and from service enablement. |
| Service probes | `systemd.py` | `unit_state()` returns bounded raw properties and distinguishes a missing unit from an unavailable manager. Each caller owns the policy for those facts. |
| Managed controller units | `reconnect.py` | `inspect_unit()` and `managed_receiver()` recognize generated and legacy units. Modified or foreign units need manual review; setup and repair also check manager overrides. |
| Hardware | `usb.py`, `bluetooth.py`, `wake.py` | Inspect devices; load drivers, pair or change wake policy only through the corresponding requested action. |
| Steam client selection | `steam.py`, `process.py` | Resolve the running native or Flatpak client independently of the event source. Respect the saved preference about starting a closed client. |
| Display and shortcuts | `display.py`, `shortcut.py`, `desktop.py` | Own DPMS refresh, restore handling and the shared refresh lock; register and remove only managed shortcuts. |
| Dependency bootstrap | `dependencies.py`, `bin/dependencies` | Plan and install tools. The shell bootstrap works before Python is installed. |
| Hardware evidence | `compatibility.py`, `hardware.py` | Keep reviewed summaries and private field reports separate from hardware decisions. Unknown hardware stays unverified. |

For a serialized live change, `startup.track_change()` stages validated saved intent before the operation and publishes it after success. Read saved intent through `startup.read_profile()`. The frozen `V1_SETTINGS` set preserves old profiles when new preferences are introduced; a new preference need not appear until explicitly saved. Do not rebuild a recovery profile from unrelated live-state drift.

The app's concise hardware table is generated from `compatibility.matrix()`. Detailed observations live in [hardware notes](../hardware-notes.md). See the [documentation maintenance map](../development/README.md#documentation-owners) before adding another explanation of an existing workflow.

## Validation and compatibility

Run the suite from the checkout:

```sh
python3 -B -m unittest discover -s tests
```

Keep a feature in one module until it needs separate responsibilities. Test observable behavior before moving it. The shared staging script copies Python packages with an `__init__.py` file. Native staging checks compare the installed files with the checkout and run the installed CLI. GUI tests require a display; physical controller, suspend and HDMI outcomes still need [field validation](../releases.md#field-validation).

The browser workflow checks TypeScript, transport recovery, reproducible bundled
assets, Chromium/Firefox flows and a real systemd user service in an isolated
test home. The required package bundle depends on this workflow. Installed
packages include the interface and verified HTTP dependency; browser build tools
are development dependencies only. Keep the native fallback until the browser
candidate has completed real desktop/hardware acceptance.

Use `button-buddy` in new user instructions. The `8bitdo-linux` command and package ID, existing desktop launcher, systemd unit names and configuration directory remain part of the upgrade contract. A documentation cleanup must not rename those installed resources or broaden what login repair owns.
