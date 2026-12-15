# PudgyPad in Steam Big Picture

The optional Decky plugin lets you refresh the TV, change controller triggers
and adjust Steam preferences from the Quick Access Menu. Use PudgyPad in your
browser for first setup, USB wake, TV sizing and diagnostics. Both interfaces
share the same settings and services.

**Experimental.** The first test target is CachyOS with KDE Plasma on Wayland
and native Steam Big Picture. Controller navigation, suspend, picture and sound
still need hands-on tests. Steam Deck Gaming Mode, Armada OS, other desktops and
Flatpak Steam each need separate plugin validation.

## Install the companion

1. [Install PudgyPad](getting-started/install.md) for your desktop user. Follow
   [first setup](user-guide.md#first-setup) and try controller input and TV refresh.
2. Follow the [Decky Loader installation guide](https://github.com/SteamDeckHomebrew/decky-loader).
   Open Steam Big Picture and look for **Decky** in the Quick Access Menu.
3. Get the plugin ZIP and its checksum from the [same build](release-channels.md)
   as the host. For a source checkout, [build the plugin](../packaging/README.md#build-the-decky-plugin)
   from that commit. The host must support [companion API 1](development/companion-api.md).
4. In the download directory, verify the checksum. Use the exact filename
   for your plugin version. Proceed only if the check reports **OK**.

   ```sh
   sha256sum -c button-buddy-decky-0.1.0.zip.sha256
   ```

5. In Decky settings, enable Developer Mode and install the intact ZIP.
   If your Decky build takes a URL, use the matching release’s direct ZIP link.
   This is a manual installation, independent of the Plugin Store or Armada Store.
6. Open **Quick Access Menu → Decky → PudgyPad** and choose **Refresh status**.
   Check the host version and receiver.

The host and plugin have independent version numbers. Changing the host’s
release channel leaves the installed plugin in Decky untouched.

## Check Decky from the desktop

Open **Help & recovery → Optional: Decky companion → Check Decky**.
Expand **Optional companion details** to inspect the local report.
The check only reads local service and file information. Verify the tab,
plugin enablement and connection in Steam itself.

| Result | Next step |
| --- | --- |
| Loader running | Open the Decky tab in Steam’s Quick Access Menu. |
| Loader inactive | The service is stopped, masked or unavailable. Follow [Decky’s recovery guidance](https://github.com/SteamDeckHomebrew/decky-loader). |
| Loader failed | Check the Loader service failure and follow Decky’s troubleshooting steps. |
| Loader missing | Install Decky Loader to use the plugin. |
| Loader unknown | Check the installation in Steam. The service or path could not be verified. |
| Plugin installed | The files and metadata are present. Open the panel to confirm it loads. |
| Plugin missing | Install the matching plugin ZIP. |
| Plugin incomplete | Reinstall the ZIP through Decky to replace missing or invalid files. |
| Plugin unknown | Verify the plugin in Decky settings before changing the installation. |

The checker looks for `plugin_loader.service` in both system and user scope and
checks `~/homebrew/services/PluginLoader`. Readable service configuration can
identify custom installations with separate plugin and data directories. See
the [upstream installer](https://github.com/SteamDeckHomebrew/decky-installer/blob/main/cli/install_release.sh)
and [Loader path configuration](https://github.com/SteamDeckHomebrew/decky-loader/blob/main/backend/decky_loader/localplatform/localplatformlinux.py).
A directory or plugin files alone cannot establish that Loader is installed.
Environment files, unresolved paths and inaccessible directories can produce
**unknown**. The check needs no administrator privileges and runs no installer,
repair or service restart.

For terminal checks, run `pudgypad doctor` or `pudgypad deps --check --with-decky`.
Decky’s status has no effect on the dependency exit code, desktop setup or
controller monitoring. See [diagnostics](diagnostics.md) before sharing a report.

## Use it from the couch

| Control | What it changes |
| --- | --- |
| Refresh status | Checks receiver and gamepad input, background services and login repair. |
| Refresh TV now | After confirmation, all displays go dark for about two seconds. HDMI audio may pause. |
| Controller | Choose **Receiver** and **Refresh when**, then **Apply controller settings**. **Turn off controller TV refresh** stops the watcher. |
| After resume | Set the delay, choose whether to start Steam or open Big Picture, and turn resume actions on or off. |
| Saved setup | Save for login, restore the saved setup or turn off login repair. |
| Open desktop app | Open the browser app for full setup, advanced settings and help. |

If a Steam sleep hook already opens Big Picture, [avoid duplicate requests](display.md#keep-an-existing-big-picture-hook).
PudgyPad runs after Linux wakes. [USB wake and Wake-on-LAN](power/README.md)
depend on your hardware.

The plugin shares the host’s controller and resume services. Closing the
browser or removing the plugin leaves these services and preferences in place.
Stop each service explicitly when needed. The plugin cannot install drivers,
install packages or change USB permissions.

## Open the desktop application

Choose **Open desktop app**. If Big Picture covers the browser, use
**Exit Big Picture** when available or leave Big Picture through Steam.
You can also launch PudgyPad from your desktop menu or run `pudgypad gui`.

In a dedicated Gaming Mode session, switch to Desktop Mode first.
PudgyPad never changes your login session.

## If the panel cannot connect

| Message or symptom | What to check |
| --- | --- |
| Host application unavailable | Install PudgyPad for the same desktop user as Decky. |
| Incompatible command interface | Pair the host and plugin from the same revision with API 1. |
| Desktop session unavailable | Sign into one local graphical desktop with a running systemd user manager. |
| TV refresh unavailable | Check for Plasma Wayland and the required display tools in **Help & recovery**. |
| Settings changed elsewhere | Refresh status and review the latest preferences before saving. |
| Action timed out | Refresh status before trying again. The action may already have completed. |
| Decky tab disappeared | Check Decky’s recovery guidance. The browser app works independently. |

The adapter locates the installed launcher and reads the desktop environment
through the user’s systemd manager. Run it as the desktop user without root
flags. It never requests a password or uses `sudo`. Display and service changes
require one active local desktop. See [session requirements](development/companion-api.md#shared-state-and-sessions).

## Build and validate

[Decky packaging](../packaging/README.md#build-the-decky-plugin) covers the ZIP,
checksum and CI checks. The frontend and Python adapter live in `plugins/decky`.
Automated checks exercise the command interface, adapter, frontend state and
package. The plugin needs its own field test even when the host is stable.

Record the host revision, plugin and Decky versions, Steam installation type,
desktop session and controller/receiver USB IDs. Check controller navigation,
opening and closing Big Picture, both interfaces together, Steam restart,
plugin reload, receiver reconnect and suspend/resume. Confirm each action
runs once. Report [PC wake, TV recovery, audio and gamepad input](hardware-notes.md#field-reports)
separately.

[Back to the guides](README.md)
