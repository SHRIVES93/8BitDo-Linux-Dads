# The Flatpak checklist is retired

Current source builds no longer produce the separate **Button Buddy ’95 Guide**
Flatpak. It only copied setup commands and duplicated the desktop app's setup
instructions. Use the [desktop installation](getting-started/install.md),
[illustrated user guide](user-guide.md) and offline **F1** help instead.

Older preview releases may still include the checklist. It was never a full
Flatpak package of Button Buddy: the host app performed controller, display
and service actions. Removing the checklist leaves that host installation and
its settings in place:

```sh
flatpak uninstall --user io.github.SHRIVES93.ButtonBuddy.Guide
```

This retirement does not affect **Steam installed through Flatpak**. Button
Buddy continues to support both native and Flatpak Steam clients.
