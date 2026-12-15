# Get back into the game

Check the simplest symptom first. If Linux is still asleep, use a wake-enabled keyboard or the power button before trying the display shortcut.

- [Controller missing](../usb.md)
- [No picture](../display.md)
- [Missing tools](../dependencies.md)
- [Setup checks](../diagnostics.md)
- [PC still asleep](../wake.md)
- [Restore a home installation](../home-recovery.md)

## Using the browser app through Remote Desktop

KDE's Remote Desktop server can show you a virtual display while the PC's physical
screen shows its login screen. Linux may report your graphical session as
`Active=no` and `State=online` in this mode. That does not mean your remote desktop
is broken. See [KDE's remote desktop modes](https://github.com/KDE/krdp/blob/master/README.md).

Run `pudgypad gui` inside that desktop to check status and edit controller labels. Use the PC’s active local desktop for setup and hardware controls. Opening PudgyPad never switches sessions or unlocks the screen.

PudgyPad needs exactly one identifiable local graphical session for your user with matching desktop and display information. Linux must show an inactive session as logged in. Background managers and another user's login screen do not count as extra desktop logins. A separate login marked `Remote=yes` is outside this setup.

[Back to PudgyPad](../../README.md)
