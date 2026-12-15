# PudgyPad in Steam Big Picture

Current source calls the app and plugin **PudgyPad**. The published preview below still uses **Button Buddy**. When upgrading, remove the old plugin from Decky before installing the renamed one. Your desktop settings stay in place.

The optional **Button Buddy** Decky plugin brings common controls into Steam's Quick Access Menu. The full **Button Buddy ’95** desktop app remains available from your application launcher. Both interfaces use the same installed core and preferences. The guided USB wake controls and TV sizing are desktop features; the plugin retains its existing controls.

**Experimental companion: host 0.32.0 and plugin 0.1.0, using API 1.** The host is available in preview; its [release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.32.0) records the current classification. Host promotion does not change the plugin's experimental status. The first validation target is **CachyOS, KDE Plasma on Wayland, and native Steam Big Picture**. Automated checks exercise the command interface, adapter, frontend state and package. Physical controller navigation, suspend/resume and TV behavior still need testing on that setup. Steam Deck Gaming Mode, Armada OS, other desktops and Flatpak Steam need separate plugin validation. The host application's support for Flatpak Steam is unchanged.

Following a [stable or nightly channel](release-channels.md)? Use the host and Decky ZIP from that channel's **same fixed release**. The instructions below pin v0.32.0. Channel updates do not automatically replace the plugin in Decky. The original v0.30.0 feature illustrations below show the unchanged controls; use the current host version and download links in the instructions.

![Button Buddy preview: install host 0.30.0, add plugin 0.1.0 through Decky, and open Button Buddy. Physical validation is still pending.](https://raw.githubusercontent.com/SHRIVES93/button-buddy-95/v0.30.0/assets/releases/v0.30.0/decky-companion.png)

## Install the companion

1. Install **Button Buddy host 0.32.0** from the [v0.32.0 release](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.32.0) using the [installation guide](getting-started/install.md). The plugin requires host API version 1, retained from v0.30.0. **v0.29.0 and older host packages are incompatible.** For development builds, use a host and plugin from the same source revision.
2. Open the desktop application and follow the [first-setup guide](user-guide.md#first-setup). Try controller input and TV refresh there first.
3. Open **Troubleshoot → System checks → Optional: Button Buddy in Steam** and choose **Check Decky**. If needed, choose **Decky install / recovery** and follow the [upstream installation instructions](https://github.com/SteamDeckHomebrew/decky-loader), then check again. Open Steam Big Picture and check that the Decky tab is available in the Quick Access Menu.
4. Download [button-buddy-decky-0.1.0.zip](https://github.com/SHRIVES93/button-buddy-95/releases/download/v0.32.0/button-buddy-decky-0.1.0.zip) and its [SHA-256 file](https://github.com/SHRIVES93/button-buddy-95/releases/download/v0.32.0/button-buddy-decky-0.1.0.zip.sha256). Verify the download with the command below and keep the plugin ZIP intact.
5. In Decky's settings, enable Developer Mode and use its ZIP installation option to select the plugin ZIP. If your Decky version offers URL installation instead, use the exact plugin ZIP link above. This is a direct GitHub download; it has not been submitted to the official Plugin Store or Armada Store.
6. Open **Quick Access Menu → Decky → Button Buddy**. Check the displayed core version and use **Refresh status** after changing the desktop setup.

To verify a downloaded ZIP from its directory:

```sh
sha256sum -c button-buddy-decky-0.1.0.zip.sha256
```

Use the matching filenames when the plugin version changes. Its version is independent of the host application version.

## Check Decky from the desktop

![Optional Decky checks: open System checks under Troubleshoot, choose Check Decky, and verify the Button Buddy panel in Steam.](https://raw.githubusercontent.com/SHRIVES93/button-buddy-95/v0.30.0/assets/releases/v0.30.0/decky-prerequisites.png)

Since v0.30.0, the host includes a local, read-only check under **Troubleshoot → System checks → Optional: Button Buddy in Steam**. **Check Decky** refreshes the optional report separately from package checks. `button-buddy doctor` includes the same local service and file information.

| Result | What it means and what to do |
| --- | --- |
| Loader running | The Decky service is active. Open Steam Big Picture and verify the Decky tab appears in the Quick Access Menu. |
| Loader inactive | Decky was detected, but its service is stopped. Use **Decky install / recovery** for the upstream recovery steps. |
| Loader failed | The Decky service reports a failure. Follow upstream troubleshooting, then check again. |
| Loader missing | The check did not find an installation in the supported locations. Install Decky if you want the optional Big Picture interface. |
| Loader unknown | The check could not establish its state, for example because systemd was unavailable or an installation could not be read. Check Decky directly in Steam and review your installation method. |
| Plugin installed | The expected Button Buddy plugin files and readable metadata were found. The displayed plugin version comes from that metadata; open Decky to confirm the plugin is enabled and loads. |
| Plugin missing | Button Buddy was not found in the detected plugin location. Follow the companion installation steps above. |
| Plugin incomplete | Some Button Buddy files or metadata are missing or invalid. Reinstall the matching plugin ZIP through Decky. |
| Plugin unknown | The plugin location or its contents could not be verified. Check the plugin in Decky's own settings before changing the installation. |

The checker reads the standard `plugin_loader.service` in system and user scope and looks for the usual `~/homebrew/services/PluginLoader` installation. It uses readable service configuration to recognize supported custom locations, including separate privileged plugin and user data directories. This follows the [upstream installer](https://github.com/SteamDeckHomebrew/decky-installer/blob/main/cli/install_release.sh) and [Loader path configuration](https://github.com/SteamDeckHomebrew/decky-loader/blob/main/backend/decky_loader/localplatform/localplatformlinux.py). A retained `homebrew` folder or old plugin files alone do not prove that Loader is still installed.

Custom services with environment files, unresolved paths or inaccessible directories can produce **unknown**. The checker leaves those installations for manual verification. It does not use administrator access, run downloaded code, install or repair Decky, or restart services.

Missing or unhealthy Decky does not block Button Buddy's desktop setup, package checks, controller monitoring or saved settings. A successful optional check confirms local service and file evidence; it cannot confirm Steam UI injection, plugin enablement, host compatibility or physical controller behavior. Use the matching host and plugin revision and verify the panel in Steam.

For the same report alongside the normal terminal prerequisites:

```sh
button-buddy deps --check --with-decky
```

Optional Decky results do not change that command's core dependency exit status. See [diagnostics](diagnostics.md) for a shareable report.

## Use it from the couch

| Control | What it changes |
| --- | --- |
| Status | Shows the selected receiver, detected gamepad input and background service state. |
| Refresh TV | Requests the existing display refresh after confirmation. All connected screens may go dark briefly and HDMI audio may pause. |
| Controller monitoring | Enables or disables the existing receiver watcher and selects its supported trigger. |
| Resume preferences | Changes whether to open Big Picture, whether to start a closed Steam client, and the resume delay. |
| Login repair | Saves, disables or restores the existing saved setup after confirmation. |
| Open desktop app | Opens the full application for setup, advanced preferences, diagnostics and offline help. |

Settings changes use the same validation as the desktop application. If another interface changed preferences while the panel was open, the panel asks you to reload the latest settings before trying the change again. Actions are never automatically repeated after a timeout.

Keep an existing Steam sleep hook in mind before enabling another Big Picture launch path. The plugin shows local diagnostic guidance; follow the [existing-hook instructions](display.md#keep-an-existing-big-picture-hook) if both paths are active.

The plugin does not install drivers or packages, change USB permissions, or create another controller listener. Reconnect and resume work stay with the existing login services. Closing the desktop app, reloading the plugin or removing it leaves those services and preferences in place. Disable a service explicitly if you want it stopped.

## Open the desktop application

On a KDE desktop running Big Picture, choose **Open desktop app**, then **Exit Big Picture** when that control is available, or leave Big Picture through Steam if it covers the new window. You can also open **Button Buddy ’95** from KDE's application launcher, or run:

```sh
button-buddy gui
```

A dedicated Gaming Mode session is a different environment. Switch to Desktop Mode before opening desktop settings there; the plugin does not switch your login session automatically.

## If the panel cannot connect

| Message or symptom | What to check |
| --- | --- |
| Host application unavailable | Install Button Buddy for the desktop user through the normal host installer or package. |
| Incompatible command interface | Update the host application and plugin together from the same revision. The plugin requires host API version 1. |
| Desktop session unavailable | Sign into the local desktop and open Button Buddy there. The plugin needs that user's graphical session and systemd user manager. |
| TV refresh unavailable | Check that this is a Plasma Wayland session with the display tools installed. Open desktop diagnostics for the specific missing prerequisite. |
| Settings changed elsewhere | Refresh status and apply the intended change again. |
| Action timed out | Check the current status before retrying; the operation may have completed. |
| Decky tab disappeared | Follow Decky's update/recovery guidance. The desktop application and core services remain independently usable. |

The adapter runs as Decky's normal host user, resolves the installed Button Buddy launcher, and obtains that user's graphical environment through the systemd user manager. Running the plugin as root is unsupported. It never requests a password or uses `sudo`. Display, desktop and service actions require a single identifiable active local desktop session; if you switch desktop environments or have multiple graphical logins, sign back into the intended desktop and refresh status.

## Wake, CEC and future features

The plugin can configure existing awake-system behavior. It cannot execute while the PC is suspended. USB wake and firmware prerequisites still apply; use the [power guide](power/README.md) for USB and Home Assistant Wake-on-LAN setup.

HDMI-CEC, HDMI Slap, more controller models and the printable Wake-on-LAN button remain [roadmap items](roadmap.md). Installing this interface does not add those hardware capabilities.

## Build and validate

See [Decky packaging](../packaging/README.md#build-the-decky-plugin) for the reproducible ZIP, checksums and CI gate. The frontend and Python adapter live in `plugins/decky`; the host API lives in the normal application package.

Before claiming a tested setup, record the host revision, plugin version, Decky version, Steam installation type, desktop/session and controller/receiver USB IDs. Exercise opening and closing Big Picture, controller-only navigation, both interfaces open together, Steam restart, plugin reload, receiver reconnect and suspend/resume. Confirm each controller action happens once. Distinguish OS wake, TV recovery and gamepad input in the report, following [hardware reports](hardware-notes.md).

[Back to the guides](README.md)
