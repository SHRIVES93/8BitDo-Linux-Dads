# Get back into the game

Check the simplest symptom first. If Linux is still asleep, use a wake-enabled keyboard or the power button before trying the display shortcut.

- [Controller missing](../usb.md)
- [No picture](../display.md)
- [Missing tools](../dependencies.md)
- [Setup checks](../diagnostics.md)
- [PC still asleep](../wake.md)
- [Restore a home installation](../home-recovery.md)

## Browser launch says the desktop session is inactive

Linux must report your local graphical desktop as active before Button Buddy
opens or changes desktop settings. An active background user-service manager
does not mean the graphical desktop is in the foreground. Separate manager and
login-screen sessions are normal; they are not extra desktop logins for your user.

Switch back to your existing desktop through the login screen, unlock it if
needed, then run `button-buddy gui` there. Button Buddy reports this condition
without switching sessions or unlocking the screen automatically. If Linux still
reports the visible desktop as inactive, include its session details when
reporting the problem; see the [contribution guide](../../CONTRIBUTING.md).

[Back to Button Buddy](../../README.md)
