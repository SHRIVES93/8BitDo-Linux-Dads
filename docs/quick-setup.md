# Guided setup reference

For first use, follow the **[illustrated setup walkthrough](user-guide.md#first-setup)**.
This reference describes the controls inside Home, their separate changes and
how to undo them.

## One flow on Home

| Step | What it does |
| --- | --- |
| **Devices** | Reads connected USB controllers, known receivers and USB Bluetooth adapters, plus connected Bluetooth controllers from BlueZ. You choose the adapter or receiver your controller uses; an explicit all-USB option helps identify unfamiliar receivers. |
| **USB wake** | One action enables wake for the chosen adapter and its capable external USB hubs, saves it for restart, and checks the observed result before continuing. The included hubs are explained before applying. |
| **TV & Steam** | Reviews the optional 8BitDo TV trigger, dependencies, resume services and login repair. The optional Xbox + X shortcut opens within the same step. |
| **Test & finish** | Offers Steam launch and a confirmed suspend test. Describes separate PC, input, picture and audio observations without assuming they passed. |

**Continue**, **Back** and **Finish setup** navigate the guide. They do not
apply a batch of hidden changes. Device discovery and row selection are
read-only. **Use this adapter and enable wake** approves the displayed adapter,
its capable external hubs and persistence. An already-enabled adapter offers
**Use this adapter and save wake**. A successful command alone does not advance
the guide: the live flag, saved on choice, device identity and included hubs
must be read back successfully. Cancellation, removal and errors keep the
wake step open. **Skip USB wake** makes no further changes and does not undo an
earlier attempt.
**Apply TV & Steam setup** approves that step's reviewed plan. You can skip
TV setup and keep existing services.
Reopening Home reads current state rather than treating a remembered wizard
completion flag as proof that setup still works.

The USB controls on Home and **Customize → USB & receiver** use the same
component and backend, with the manual on/off and temporary choices in Customize.
See [USB wake](wake.md) for persistence, shared hubs,
administrator authorization and rollback. Bluetooth pairing stays available
in **Customize → Bluetooth**; connected Bluetooth pads point to the adapter
that owns their USB wake policy when Linux supplies a matching USB path and
identity. Non-USB or unidentifiable radios have explicit guidance and cannot
silently select another adapter.

## What TV & Steam setup changes

- It checks the local Plasma Wayland session, active displays, required tools,
  physical joystick input and login services. A blocker stops the TV setup
  before it changes anything. Other USB wake choices remain independent.
- Where [automatic dependency installation](dependencies.md) is available, it
  requests missing GUI, USB and KScreen packages from the distribution's
  configured repositories. For an unbound Xbox interface it can load the
  system xpad module, which may bind other compatible controllers too.
- For a new setup, it checks the physical 8BitDo joystick's Xbox/Guide button
  and enables [Xbox button refresh](reconnect.md) for the selected USB ID. Each
  matching controller gets one successful refresh per connection. Wait for
  connection, then tap Xbox alone to turn **all screens** off for two seconds
  and back on. HDMI audio can briefly pause. Setup does not change resolution
  or flash the display as an implicit test.
- It preserves explicit reconnect and resume display choices. If you want
  the controller to handle every refresh, use **After resume → Leave screens
  unchanged** later. A saved resolution switch requires review before
  starting an inactive listener. The existing executable Steam sleep hook at
  `/usr/lib/systemd/system-sleep/steam-bigpicture` remains the owner of its
  Big Picture request, and Button Buddy disables its duplicate request.
- Otherwise, if the selected Steam client is installed and Big Picture is
  enabled in settings, setup starts the resume listener at login. It respects
  the choice about starting Steam when closed. Steam remains optional.
- After verification, it saves a private [login repair profile](customization/settings.md#repair-settings-at-login)
  for preferences, enabled services and the managed TV shortcut. Repeating
  setup respects an existing decision to turn off login repair.

The broader device list does not extend the automatic TV watcher to every
controller. The watcher still targets the supported 8BitDo USB input path.
Steam Input mappings, firmware and Bluetooth pairings remain separate user
choices. USB wake is controlled by the preceding wizard step, not silently
enabled by the TV setup plan.

## Terminal equivalent for TV setup

`button-buddy setup` previews the TV/Steam plan without installing packages,
starting services or flashing displays. If several receivers are connected,
use `button-buddy devices` and add your selected `--port 1-11.2` to the preview
and apply commands.

`button-buddy setup --apply` approves the current TV/Steam plan as your desktop
user. The desktop may prompt for administrator authentication. This command
does not apply USB wake settings; the [wake commands](wake.md#terminal-controls)
provide the same explicit per-device choice as the graphical guide.

## Verify or undo

With Linux awake, connect the controller and test the selected trigger.
For the default, press and release Xbox alone. The TV should refresh once;
the next connection arms another tap. Steam may also open Guide. The
optional Xbox + X mapping provides a repeatable manual refresh after setup.

Run the TV check again to inspect its services. Repeating setup skips working
components. **USB & receiver → Turn off controller refresh** stops its watcher.
Clear **After resume → Run actions after resume** to stop the separate resume
listener. **Recovery → Turn off login repair** removes the saved recovery
copy while keeping current settings. Use **Restore previous settings** in
the wake controls to undo a managed USB policy; simply turning wake off saves
a deliberate off choice instead.

When changing existing settings, TV setup saves a private
`config.before-setup-*` copy beside the [configuration file](customization/settings.md#configure).
If activation or verification fails, it attempts to restore preferences and
service states and reports recovery failures. Installed packages and loaded
drivers remain available. Check the plan again before retrying.

## Ready to test or play

**Launch Steam Big Picture** opens the selected client now, even when the
resume preference normally leaves Steam closed. The CLI equivalent is
`button-buddy play`; neither action changes the resume preference.

**Try suspend** asks for confirmation before sleeping this computer. Save
your game first and keep a keyboard or power button available. A receiver
light and an enabled wake flag are not proof that Linux resumed. Check PC
wake, Steam input, TV picture and audio separately. **Finish setup** completes
the guide without marking those physical outcomes as tested.
