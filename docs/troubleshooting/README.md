# Get back into the game

Check the simplest symptom first. If Linux is still asleep, use a wake-enabled keyboard or the power button before trying the display shortcut.

- [Controller missing](../usb.md)
- [No picture](../display.md)
- [Missing tools](../dependencies.md)
- [Setup checks](../diagnostics.md)
- [PC still asleep](../wake.md)
- [Restore a home installation](../home-recovery.md)

## Using the browser app through Remote Desktop

**For setup and tests, use the TV or monitor you’ll play on.** Check the controller,
wake, picture and sound there. [KDE Remote Desktop (RDP)](https://github.com/KDE/krdp/blob/master/README.md)
can show a virtual desktop while the PC’s sign-in screen has control of the gamepad.
An SSH session may also lack access to the controller or display.

If PudgyPad finds the receiver but reports **Permission denied**, unlock your
existing desktop at the PC and retry there. In **Connect**, choose **Look again**
and select the receiver. For a Pro 3 that’s already selected, choose **Check again**.

You can still check status and edit labels in a shared KDE session that Linux
reports as `Active=no` and `State=online`. Opening PudgyPad never switches
sessions or unlocks the screen.

PudgyPad needs exactly one identifiable local graphical session for your user with matching desktop and display information. Linux must show an inactive session as logged in. Background managers and another user's login screen do not count as extra desktop logins. A separate login marked `Remote=yes` is outside this setup.

[Back to PudgyPad](../../README.md)
