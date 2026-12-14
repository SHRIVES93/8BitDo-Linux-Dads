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

Run `button-buddy gui` inside that desktop to open the browser app. You can view
status and edit controller labels. Setup and hardware controls continue to require
the PC's active local desktop, and the Home notice explains this limitation.
Button Buddy never switches sessions or unlocks the screen when opening the app.

Browser launch still requires one identifiable local graphical session for your
user with matching desktop and display information. Inactive sessions must also
be confirmed as logged in. Separate background managers and another user's
login-screen session do not count as extra desktop logins. Distinct remote logins
reported by Linux as `Remote=yes` are not covered by this launch compatibility.

If an older build rejects the working remote desktop, update Button Buddy rather
than changing the PC's foreground session to get past its launch check.

[Back to Button Buddy](../../README.md)
