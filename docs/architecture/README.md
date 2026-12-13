# Button Buddy internals

Both the checkout and the installed launcher load the Python package in `src/button_buddy`. Run the following from the checkout to exercise it with temporary settings.

```sh
python3 -B -m unittest discover -s tests
```

| Layer | Owner | Boundary |
| --- | --- | --- |
| Commands | cli.py | Parse arguments and route to the same actions used by the GUI. |
| Desktop | gui/ | Render the Tk pages, dispatch commands on a worker and keep Tk calls on the main thread. |
| Hardware | usb.py, bluetooth.py, wake.py | Inspect the operating system and apply only changes the user requested. |
| Session | session.py, steam.py, process.py | Watch logind and check the active desktop. Resolve Steam independently of the event source. |
| Display | display.py, shortcut.py, desktop.py | Own the DPMS sequence and register or remove the user shortcut. |
| Preferences | config.py | Read and validate the existing assignment file. Keep home and package upgrades compatible. |
| Dependencies | dependencies.py and bin/dependencies | Plan and install missing tools even before Python exists. |

Keep a feature in one module until it needs separate responsibilities. Add a test for the observable behavior before moving it. The shared staging script copies Python packages with an __init__.py file. The native staging test compares those files against the checkout and runs the installed CLI.

The existing command path, desktop launcher, unit name and configuration directory are part of the upgrade contract. The desktop command and the systemd service can reach the same actions. Each must respect the user's explicit Steam settings and leave the default display mode alone.
