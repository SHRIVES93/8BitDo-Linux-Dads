# Automatic setup for a USB receiver

Use Automatic setup in a local KDE Plasma Wayland session after installing Button Buddy. Plug in your 2.4 GHz receiver and turn the controller on. Leave it connected while setup runs. Bluetooth pairing and manual Xbox + X bindings are in the [step-by-step guide](setup.md).

## From the desktop

Open **Home** and review the checks. Select a receiver if needed. Choose **Set everything up for me** to authorize the listed changes in one click. Use **Check again** after fixing a blocker. Choose **Advanced · Step by step** to control each part yourself.

## From a terminal

Run `button-buddy setup` to preview the changes without installing packages, starting services or flashing any screens. If several receivers are connected, use `button-buddy devices` and add the same `--port 1-11.2` to both commands, substituting your own port.

Run `button-buddy setup --apply` as your desktop user to approve the current plan. The desktop may prompt for administrator authentication. When graphical authorization is unavailable, follow the printed dependency command in your terminal, then repeat the check.

## What changes

- Automatic setup checks the desktop, active displays, required tools, physical joystick input and login services. A blocker stops setup before it changes anything.
- On supported systems it requests missing GUI, USB and KScreen packages from your configured distribution repositories. For an unbound Xbox interface it can load the system xpad module. Loading xpad can affect other compatible controllers.
- For a new setup, it checks that the physical joystick exposes Xbox (Guide) and enables [Xbox button refresh](reconnect.md) for the chosen USB ID. Each matching controller can trigger one refresh per connection. Wait for it to connect, then tap Xbox by itself to switch **all screens** off for two seconds and back on. HDMI audio can briefly cut out. Setup never switches resolution or tests the display by flashing it.
- It preserves explicit reconnect and resume display choices. To avoid two refreshes, choose **Customize → After resume → Leave screens unchanged**. A saved resolution switch requires manual review before starting an inactive listener. It keeps the executable Steam hook at `/usr/lib/systemd/system-sleep/steam-bigpicture` and disables the helper's duplicate Steam request. Otherwise, if the selected Steam client is installed and Big Picture is enabled in settings, it starts the resume listener at login. It respects your choice about starting Steam when closed. Check any other custom hooks yourself.
- After verification, setup saves a private [login repair profile](customization/settings.md#repair-settings-at-login). It checks your saved settings, enabled services and managed TV shortcut at each desktop login. If you turn off login repair, repeating setup respects that choice.
- Steam is optional. To install it separately, see [dependency options](dependencies.md). Setup leaves Steam Input bindings, system wake policy, firmware, USB hubs and Bluetooth pairings alone.

## Verify or undo

Leave the computer awake. Let the controller connect to the dongle, then press and release Xbox by itself. The TV should refresh once. The next connection arms another tap. Steam may also open Guide. If it stays blank, use [Xbox + X](display.md#map-a-controller-shortcut). Check [USB wake and BIOS settings](wake.md) separately before testing suspend.

Run the check again to verify the services. Repeating setup skips working components. To stop the watcher, use **USB & receiver → Stop watcher**. To stop the separate resume listener, use **Service → Disable**.

When updating existing settings, setup saves a private `config.before-setup-*` copy beside the [configuration file](../README.md#configure). Review it to restore prior options in **After resume**. If activation or verification fails, setup attempts to restore settings and service states and reports recovery failures. Installed packages and loaded drivers remain available. Check the plan again before retrying.

## Ready to play

When the checks pass, **Launch Steam Big Picture** opens the selected client now, even if you normally leave Steam closed. The CLI equivalent is `button-buddy play`. Neither changes your resume preference. If Steam is unavailable you can still use the controller tools.

**Check wake settings** opens the receiver page. Use **Preview wake path** to inspect the receiver and its hubs. **Try suspend** asks for confirmation before suspending this computer. Save your game first and keep a keyboard or the power button within reach. Check picture, audio and Steam separately after waking.
