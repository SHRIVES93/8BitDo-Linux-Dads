# Guided setup reference

For first use, follow the **[illustrated setup walkthrough](user-guide.md#first-setup)**.
This reference describes the controls inside Home, their separate changes and
how to undo them.

## One flow on Home

This development checkout starts with a visual controller picker. These screens
are not part of the published v0.32.0 package yet; use that release's tagged
guide when following the existing preview.

Choose a product photo (or **I’m not sure / another controller**), then give the
controller a name, a color in Button Buddy and an optional preferred player.
**Save & connect** saves a private label and opens the connection guide. Photos
are bundled for offline use. A catalog entry identifies a model; it does not
certify Linux, wake or TV support. The exact Rare 40th Anniversary model is
listed separately from other Ultimate and Pro controllers.

| Step | What it does |
| --- | --- |
| **Connect** | Reads connected USB controllers, receivers and USB Bluetooth adapters, plus connected Bluetooth controllers from BlueZ. Choose its connection card, then **Use this device** to link the label and continue. **Show device details** reveals the technical table and all-USB option. No hardware settings change in this step. |
| **USB wake** | One action enables wake for the chosen adapter and its capable external USB hubs, saves it for restart, and checks the observed result before continuing. The included hubs are explained before applying. |
| **TV & Steam** | Keeps the original device selected, determines its supported setup and applies the reviewed dependency, driver, TV trigger, resume service and login repair actions. The optional Xbox/Guide/Home + X shortcut opens within the same step. |
| **Test & finish** | Runs requested Steam, display and suspend tests, then asks what you observed. Each question accepts **Yes, it worked**, **No, it didn't** or **Not tested**, with next steps for failures. |

**Continue**, **Back** and **Finish setup** navigate the guide. They do not
apply a batch of hidden changes. Device discovery and row selection are
read-only. **Use this adapter and enable wake** approves the displayed adapter,
its capable external hubs and persistence. An already-enabled adapter offers
**Use this adapter and save wake**. A successful command alone does not advance
the guide: the live flag, saved on choice, device identity and included hubs
must be read back successfully. Cancellation, removal and errors keep the
wake step open. **Skip USB wake** makes no further changes and does not undo an
earlier attempt.
**Apply recommended setup** approves that step's reviewed plan and executes
it in the app, with a desktop administrator prompt when required. You can skip
TV setup and keep existing services.
Home remembers controller labels, not a claim that setup works. **Set up
connection** starts a new explicit device choice and clears earlier session
answers. The guide re-reads hardware before applying setup. **Save for later**
returns to the saved cards without additional hardware changes.

Choose the device once. The TV step displays the same device's name, USB ID
and port instead of asking for a receiver again. **Choose a different device**
returns to the first step. A removed device, replacement on that port or
changed USB hub path invalidates the pending setup; another connected receiver
is never used as a fallback. Connected Bluetooth controllers retain their own
selection while USB wake is applied to their matching adapter. A device that
does not support the automatic 8BitDo TV flow can still complete its wake and
physical checks without configuring a different receiver.

The USB controls on Home and **Customize → USB & receiver** use the same
component and backend, with the manual on/off and temporary choices in Customize.
The **Guided setup** button in Customize carries its explicitly selected
device into Home after verifying it is still connected. The desktop does not
hand off a raw wake preview for the user to paste into a terminal.
See [USB wake](wake.md) for persistence, shared hubs,
administrator authorization and rollback. Bluetooth pairing stays available
in **Customize → Bluetooth**; connected Bluetooth pads point to the adapter
that owns their USB wake policy when Linux supplies a matching USB path and
identity. Non-USB or unidentifiable radios have explicit guidance and cannot
silently select another adapter.

## Names, colors and Steam players

Saved cards show each controller's photo, name, color, preferred player and
dated Steam observation. Colors only label the app; they do not change the
controller's lights. Names and colors can distinguish two copies of one model.
USB links identify a receiver by port and USB ID, not a unique physical pad;
Bluetooth links use the detected address and adapter. Two labels cannot claim
the same exact connection. **Edit → Forget linked connection**, then **Save
changes**, removes only the label's link. **Remove controller label** leaves
hardware, Steam and service settings intact.

**Preferred player** is your preference, not Steam's live order. **Steam player**
opens guidance and Steam Big Picture. Identify the controller in Steam, check
the game's controller order when available, choose the observed player and
select **I checked this in Steam**. The card records that manual observation
with a UTC date. It never reads or sets Steam's live player number. Reconnection
or another game can change the order; repeat the check when needed. Changing
the model, linked connection or preferred player clears an old confirmation;
changing only the name or app color preserves it.

Labels are private local data in `controller-profiles.json` beside the main
configuration file. A stale edit or busy settings operation is refused without
blocking the interface. **Reload controller labels** discards the current form
and reads the latest saved labels. Invalid or newer-format data is preserved
for troubleshooting, not overwritten with an empty list.

## Device and TV details

Connection cards are the normal view. **Show device details** reveals the full
USB table. The TV step shows the changes it will make; **Show technical details**
reveals its checks. **Customize** and **Troubleshoot** remain available for
individual settings, diagnostics and recovery.

## What TV & Steam setup changes

- It checks the local Plasma Wayland session, active displays, required tools,
  physical joystick input and login services. A blocker stops the TV setup
  before it changes anything. Other USB wake choices remain independent.
- Where [automatic dependency installation](dependencies.md) is available, it
  requests missing GUI, USB and KScreen packages from the distribution's
  configured repositories. For an unbound Xbox interface it can load the
  system xpad module, which may bind other compatible controllers too.
- For a new setup, it checks the physical 8BitDo joystick's Xbox/Guide/Home button
  and enables [Xbox/Guide/Home button refresh](reconnect.md) for the selected USB ID. Each
  matching controller gets one successful refresh per connection. Wait for
  connection, then tap Xbox/Guide/Home alone to turn **all screens** off for two seconds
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
- If an unchanged Button Buddy controller service is saved on disk but has
  not been registered by the desktop service manager, setup can review and
  perform that registration refresh itself. It checks the exact service again
  before starting it. Customized, foreign or unexpectedly active services still
  require review; setup does not replace them.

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
For the default, press and release Xbox/Guide/Home alone. The TV should refresh once;
the next connection arms another tap. Steam may also open Guide. The
optional Xbox/Guide/Home + X mapping provides a repeatable manual refresh after setup.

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

## Answer the test questions

The guide asks about **controller input**, **the controller's TV trigger while
Linux is awake**, **controller wake from suspend**, **picture after resume**
and **audio after resume** in that order. Choose **Yes, it worked**, **No, it
didn't** or **Not tested**, then **Next check**. **Previous check** lets you
correct an answer. A negative answer shows relevant recovery guidance in the
same screen. Finishing is allowed with failures or untested checks.

Answers are saved privately with UTC dates for the exact selected connection.
Earlier successes, failures and untested answers remain in history when you
correct an answer or start a new trial. Relevant settings, kernel or app build
changes mark affected checks for a retest; controller names and app colors do
not. The app also checks the selected USB port's current wake switch, saved
wake policy and actual upstream path, plus the enabled/running states of the
watcher and resume listener where they affect that check. Changed or unreadable
context keeps the older observation in history and asks for another test.

These checks run in the background when you select a connection, re-enter its
test screen or record a new trial. They do not continuously monitor firmware,
GPU/Steam versions or an already-open screen. The dated answer remains a user
observation. Cancelling a trial confirmation preserves the prior current answers.
Closing and reopening the app retains the history. Unsupported or malformed
history files are preserved and reported, never silently reset.

**Save selected diagnostics** writes a private JSON file for your review. It
includes that connection's observations and bounded diagnostics, omits other
controllers and raw journals, and never uploads anything. These observations
do not identify the firmware wake source or establish hardware certification.
The export includes only approved public fields and checked value formats.
Arbitrary display names, local comparison hashes, raw DMI identity text and
unknown future metadata stay out of the shared copy; the original history is
preserved. The app keeps known motherboard catalog references, numeric display
modes and relevant service/wake states when available. Review the file before
sharing and add any additional hardware details deliberately.

**Launch Steam Big Picture** opens the selected client now, even when the
resume preference normally leaves Steam closed. The CLI equivalent is
`button-buddy play`; neither action changes the resume preference.

**Test screen refresh** asks before executing the display command. It does
not test the controller button or its Steam Input mapping. Confirm the TV
trigger only after actually using that trigger with Linux awake.

**Try suspend** asks for confirmation before sleeping this computer. Save
your game first and keep a keyboard or power button available. A receiver
light and an enabled wake flag are not proof that Linux resumed. Check PC
wake, Steam input, TV picture and audio separately. If you used a keyboard or
power button after the controller failed, answer **No** for controller wake.
**Finish setup** retains your answers in the session summary, applies no further
changes and leaves unanswered checks marked **Not tested**.
