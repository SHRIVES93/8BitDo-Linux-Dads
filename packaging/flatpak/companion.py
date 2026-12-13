#!/usr/bin/python3
"""A sandboxed guide. No command entered here runs on the host."""
import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

APP_ID = "io.github.SHRIVES93.ButtonBuddy.Guide"
STEPS = [
    ("Check your desktop", "Install the native helper first. Run the copied command in a host "
     "terminal to check your session and available tools.", "button-buddy doctor"),
    ("Connect a controller", "Plug in the receiver, power on the controller and wait for a steady "
     "connection. For Bluetooth, enable pairing mode and scan nearby devices.", "button-buddy devices"),
    ("Set up Xbox button refresh", "In the host helper, open Home, review the checks and choose "
     "Set everything up for me. The controller must already be connected.", "button-buddy gui"),
    ("Tap Xbox once", "With Linux awake, press and release Xbox by itself. Check that the TV "
     "refreshes once and sound returns. Steam may also show Guide.", None),
    ("Check the trigger", "Reconnect the controller. The TV should wait for your next Xbox tap. "
     "For automatic refresh instead, use USB & receiver in the host app.", None),
]


def guide(app):
    win = Gtk.ApplicationWindow(application=app, title="Button Buddy ’95 Guide")
    win.set_default_size(530, 660)
    panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    for side in ("top", "bottom", "start", "end"):
        getattr(panel, "set_margin_" + side)(24)
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_child(panel)
    win.set_child(scroll)
    icon = Gtk.Image.new_from_icon_name(APP_ID)
    icon.set_pixel_size(88)
    panel.append(icon)
    title = Gtk.Label(label="Button Buddy ’95")
    title.add_css_class("title-1")
    panel.append(title)
    panel.append(Gtk.Label(label="8BitDo Linux Dads  •  Setup companion"))
    panel.append(Gtk.LinkButton.new_with_label(
        "https://github.com/SHRIVES93/8BitDo-Linux-Dads/releases", "Get the Linux host helper"))
    panel.append(Gtk.Label(label="Check off each step as you go. This guide only copies commands. "
                           "Run them in your desktop terminal.", wrap=True, xalign=0))
    progress = Gtk.ProgressBar(show_text=True)
    panel.append(progress)
    boxes = []

    def update(_=None):
        done = sum(box.get_active() for box in boxes)
        progress.set_fraction(done / len(STEPS))
        progress.set_text(f"{done} of {len(STEPS)} steps complete")

    def copy(button, cmd):
        button.get_clipboard().set(cmd)
        status.set_text("Copied. Review the command in your host terminal.")

    for number, (name, hint, command) in enumerate(STEPS, 1):
        box = Gtk.CheckButton(label=f"{number}. {name}")
        box.add_css_class("heading")
        boxes.append(box)
        box.connect("toggled", update)
        panel.append(box)
        panel.append(Gtk.Label(label=hint, xalign=0, wrap=True))
        if command:
            button = Gtk.Button(label=f"Copy  {command}")
            button.connect("clicked", copy, command)
            panel.append(button)
            if command == "button-buddy devices":
                bt = "button-buddy bluetooth scan"
                button = Gtk.Button(label=f"Copy  {bt}")
                button.connect("clicked", copy, bt)
                panel.append(button)
    status = Gtk.Label(label="Checklist progress resets when you close the guide.", wrap=True)
    panel.append(status)
    update()
    return win


if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        Gtk.init()
        window = guide(None)
        assert window.get_child()
        window.destroy()
    else:
        application = Gtk.Application(application_id=APP_ID)
        application.connect("activate", lambda app: (app.get_active_window() or guide(app)).present())
        sys.exit(application.run(sys.argv))
