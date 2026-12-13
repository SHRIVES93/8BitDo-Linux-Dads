"""Render the desktop windows with a fictional local session and no hardware access."""
from pathlib import Path
import subprocess
import tempfile
from src.button_buddy import config, gui, quicksetup

def capture(win, name):
    root.update()
    win.update_idletasks()
    subprocess.run(["import", "-window", str(win.winfo_id()), "screenshots/" + name + ".png"], check=True)

with tempfile.TemporaryDirectory() as tmp:
    Path("screenshots").mkdir(exist_ok=True)
    config.CONFIG = Path(tmp) / "config"
    root = gui.tk.Tk()
    app = gui.App(root, None)
    root.update()
    app.guide.quick.show(quicksetup.Plan(
        port="1-2", choices=(("1-2", "2dc8:2031"),),
        actions=["Start TV refresh at login. All screens turn off for two seconds on the first "
                 "standalone Xbox tap. HDMI audio may briefly cut out.",
                 "Enable Big Picture after resume at login. Leave Steam running.", quicksetup.PROTECT],
        checks=["CachyOS  •  KDE  •  wayland", "Required tools installed.",
                "8BitDo 2dc8:2031 on 1-2  •  USB wake enabled",
                "Test suspend separately. A USB wake flag alone cannot confirm a hardware wake.",
                "Xbox button detected. The watcher covers physical gamepads with this USB ID.",
                "Plasma Wayland has an active display."]))
    capture(root, "home")
    app.show_guide()
    capture(app.user_guide.window, "guide")
    app.user_guide.window.destroy()
    app.open_settings("After resume")
    capture(root, "resume")
    app.service_action = lambda _: None
    app.open_settings("Service")
    app.logs.configure(state="normal")
    app.logs.insert("end", "Login repair is on for resume settings, resume listener, 2dc8:2031 xbox.")
    app.logs.configure(state="disabled")
    capture(root, "service")
    app.shortcut_wizard.show(1)
    app.open_settings("Shortcut")
    capture(root, "shortcut")
    root.destroy()
