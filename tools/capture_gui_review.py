"""Capture real Tk controls with simulated devices; never perform setup actions.

Run under Xvfb with the CI-only Pillow dependency. Importing this module does
not import the app, create a window, run commands, or write files. Screenshots
are review evidence, not hardware acceptance results or image-diff tests.
"""
import argparse
from contextlib import ExitStack
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from unittest.mock import patch


def sample_devices():
    def device(port, identity, name, kind, state, parents=(), saved=False):
        hubs = [dict(node, editable=node["kind"] == "hub", managed_by=[]) for node in parents]
        inputs = ["/dev/input/event90"] if kind in ("receiver", "controller") else []
        return {"port": port, "id": identity, "name": name, "kind": kind, "wakeup": state,
                "gamepads": inputs, "inputs": inputs, "drivers": ["btusb" if kind == "bluetooth" else "xpad"],
                "xpad_candidate": False, "parents": list(parents),
                "wake_policy": {"state": state, "managed": saved, "persistent": saved,
                                "manageable": state in ("enabled", "disabled"),
                                "saved_state": state if saved else None,
                                "managed_identity": identity if saved else None,
                                "include_parents": saved and bool(hubs), "parents": hubs,
                                "reason": "" if state in ("enabled", "disabled") else
                                "Linux does not expose a USB wake switch for this fixture."}}

    parents = ({"port": "1-11", "id": "05e3:0608", "kind": "hub", "wakeup": "disabled"},
               {"port": "usb1", "id": "1d6b:0002", "kind": "root", "wakeup": "disabled"},
               {"port": "0000:00:14.0", "id": "", "kind": "host", "wakeup": "enabled"})
    return [device("1-11.2", "2dc8:2031", "Fixture receiver A", "receiver", "disabled", parents),
            device("1-12", "2dc8:2031", "Fixture receiver B", "receiver", "enabled", saved=True),
            device("1-5", "8087:0026", "Fixture Bluetooth adapter", "bluetooth", "disabled"),
            device("1-7", "045e:02ea", "Fixture wired controller", "controller", "unsupported")]


def capture(output):
    # GUI and screenshot imports stay inside the explicitly invoked command.
    import faulthandler
    from PIL import ImageGrab, features
    import subprocess
    from tkinter import font, messagebox, ttk

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src.button_buddy import bluetooth, config, gui, power_on, quicksetup, reconnect
    from src.button_buddy.gui import devices, quick_setup, settings, shortcut_wizard, usb_wake

    if not os.environ.get("DISPLAY") or not features.check_feature("xcb"):
        raise RuntimeError("Use Xvfb and a Pillow build with XCB support for real Tk captures.")
    output.mkdir(parents=True, exist_ok=False)
    rows = sample_devices()
    # Use reviewed documentation with synthetic DMI values, never the capture
    # host's hardware. This remains a presentation fixture, not a field test.
    motherboard = power_on.report(identity={"board_vendor": "Micro-Star International Co., Ltd.",
                                           "board_name": "Z390-A PRO", "bios_version": "Fixture BIOS"})
    controllers = [{"name": "Fixture Bluetooth controller", "address": "02:00:00:00:00:01",
                    "adapter": "hci0", "usb_port": "1-5", "usb_id": "8087:0026",
                    "paired": True, "connected": True, "trusted": True}]
    captures, errors = [], []

    def blocked(*_args, **_kwargs):
        raise AssertionError("GUI review cannot execute hardware, service, or setup commands.")

    def command(*args, **_kwargs):
        if args[0] == "devices":
            return deepcopy(rows)
        if args[:2] == ("bluetooth", "list"):
            return deepcopy(controllers)
        if args[:2] == ("startup", "status"):
            return "Fixture: login repair is off. No settings have been saved."
        return blocked()

    def run(_label, work, done):
        done(work())

    with tempfile.TemporaryDirectory(prefix="button-buddy-gui-review-") as temporary, ExitStack() as stack:
        progress = stack.enter_context((output / "progress.log").open("w", encoding="utf-8"))
        stack.callback(faulthandler.cancel_dump_traceback_later)

        def checkpoint(phase):
            line = "[GUI capture] " + phase
            print(line, flush=True)
            progress.write(line + "\n")
            progress.flush()
            # A native Tcl event loop can starve Tk's own after callbacks.
            # Rearm only at operation boundaries, never from layout callbacks.
            faulthandler.dump_traceback_later(30, exit=True)

        config_path = Path(temporary) / "config"
        stack.enter_context(patch.object(config, "CONFIG", config_path))
        stack.enter_context(patch.object(subprocess, "run", side_effect=blocked))
        stack.enter_context(patch.object(subprocess, "Popen", side_effect=blocked))
        stack.enter_context(patch.object(bluetooth, "connected_controllers", return_value=controllers))
        stack.enter_context(patch.object(power_on, "report", return_value=motherboard))
        stack.enter_context(patch.object(reconnect, "inspect_unit", return_value={
            "state": "missing", "id": None, "trigger": None}))
        stack.enter_context(patch.object(gui.doctor, "report", return_value={
            "distribution": "Fixture Linux", "desktop": "Plasma", "session": "wayland",
            "usb": [{"id": "2dc8:2031", "gamepad": True, "wake": "disabled"}],
            "watcher": "inactive", "listener": "active", "kscreen": False,
            "bluetoothctl": True, "big_picture": False, "steam_hook": False,
            "power_on": motherboard,
            "guidance": ["Simulated report. Choose a receiver in Home to configure USB wake."]}))
        stack.enter_context(patch.object(shortcut_wizard.ShortcutWizard, "check"))
        for module in (gui, devices, quick_setup, settings, usb_wake):
            stack.enter_context(patch.object(module, "command", side_effect=command))
        checkpoint("creating Tk root")
        root = gui.tk.Tk()
        root.report_callback_exception = lambda kind, value, _trace: errors.append(f"{kind.__name__}: {value}")
        update = root.update
        update_started = None
        slow_geometry = []
        geometry_reported = False

        def geometry(widget):
            if not hasattr(widget, "winfo_geometry"):
                return {"widget": str(widget)}
            state = {"widget": str(widget), "bounds": widget.winfo_geometry(),
                     "requested": [widget.winfo_reqwidth(), widget.winfo_reqheight()],
                     "viewable": bool(widget.winfo_viewable())}
            if "wraplength" in widget.keys():
                state["wraplength"] = widget.cget("wraplength")
            return state

        def trace_geometry(event):
            # A stalled native update may starve after callbacks. Configure
            # events still expose its changing geometry without scheduling
            # more layout work or weakening the independent 30-second guard.
            nonlocal geometry_reported
            if update_started is None or geometry_reported or time.monotonic() - update_started < 3:
                return
            slow_geometry.append(geometry(event.widget))
            if len(slow_geometry) < 24:
                return
            geometry_reported = True
            card = app.quick.wake.power_on
            report = {"events": slow_geometry, "labels": [geometry(widget) for widget in
                      (app.quick.progress, app.quick.device_info, app.quick.wake.details,
                       card.heading, card.verdict, card.hardware, card.receiver, card.detail)],
                      "viewports": [{"frame": geometry(page), "content": geometry(page.content),
                                     "canvas": geometry(page.canvas),
                                     "scrollregion": page.canvas.cget("scrollregion")}
                                    for page in (app.zoom.viewport, app.quick.content)]}
            (output / "layout-stall.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            print("[GUI layout] " + json.dumps(report), flush=True)

        def traced_update():
            nonlocal update_started, geometry_reported
            checkpoint("Tk update begin")
            update_started = time.monotonic()
            slow_geometry.clear()
            geometry_reported = False
            try:
                update()
            finally:
                update_started = None
            checkpoint("Tk update end")

        root.update = traced_update
        try:
            checkpoint("constructing fixture App")
            app = gui.App(root, None)
            root.bind("<Configure>", trace_geometry, add="+")
            checkpoint("App constructed; populating fixtures")
            app.run = run
            root.attributes("-zoomed", False)
            root.geometry("1800x1000+0+0")
            app.quick.scan_devices()
            app.scan_usb()
            app.usb.selection_set("1-11.2")
            app.show_usb(None)
            app.scan_bt("list")
            app.diagnose()
            app.show_resume_status({"LoadState": "loaded", "ActiveState": "inactive", "UnitFileState": "enabled"})
            app.recovery_action("status")
            app.setup.write("Fixture dependency report: core and USB tools are installed.\nNo package operation is run.")
            app.setup.selected["usb"].set(True)
            app.setup.selected["bluetooth"].set(True)
            app.action.set("Temporarily switch resolution or refresh rate")
            app.display_options()
            app.output.configure(values=("Fixture HDMI-A-1", "Fixture DP-1"))
            app.output.set("Fixture HDMI-A-1")
            app.temp.configure(values=("1920x1080@60", "3840x2160@120"))
            app.temp.set("1920x1080@60")
            # A temporary local label demonstrates the saved-controller screens;
            # it does not identify a real device or change hardware settings.
            app.controllers.choose_model("ultimate-3-mode")
            app.controllers.forward()
            app.controllers.colorway.set("rare-40th")
            app.controllers.nickname.set("Fixture family room controller")
            app.controllers.color.set("blue")
            app.controllers.player.set("Player 1")
            app.controllers.save()
            fixture_profile = app.controllers.active_id
            app.controllers.show_library()

            def reset_view(page=None):
                app.zoom.canvas.xview_moveto(0)
                app.zoom.canvas.yview_moveto(0)
                if page is not None:
                    page.canvas.xview_moveto(0)
                    page.canvas.yview_moveto(0)
                root.update()

            def take(name):
                if len(captures) >= 250:
                    raise RuntimeError("GUI review exceeded its 250-image safety limit.")
                checkpoint(f"capturing {app.zoom.percent}% {name}")
                root.title(f"GUI review · simulated devices · {app.zoom.percent}% · {name}")
                root.update()
                if errors:
                    raise RuntimeError("Tk callback failed: " + "; ".join(errors))
                filename = f"{app.zoom.percent:03d}-{name}.png"
                ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / filename)
                captures.append({"file": filename, "zoom_percent": app.zoom.percent, "view": name})
                checkpoint("saved " + filename)

            def control(parent, text):
                children = [parent]
                while children:
                    widget = children.pop()
                    if isinstance(widget, ttk.Button) and widget.cget("text") == text:
                        return widget
                    children.extend(widget.winfo_children())
                raise RuntimeError(f"Review control not found: {text}")

            def viewports(widget):
                parent = widget.master
                while parent is not None:
                    if isinstance(parent, gui.ScrollablePage):
                        yield parent
                    parent = getattr(parent, "master", None)

            def focused(name, widget):
                # Focus/reveal only: never invoke the selected setup action.
                checkpoint(f"revealing {name} at {app.zoom.percent}%")
                widget.focus_force()
                root.update()
                viewport = next(viewports(widget), None)
                if viewport is not None:
                    viewport.reveal(widget)
                    root.update()
                take(name)
                captures[-1]["focused_widget"] = {"widget": str(widget),
                    "bounds": [widget.winfo_rootx(), widget.winfo_rooty(),
                               widget.winfo_width(), widget.winfo_height()]}

            def table_views(name, tree):
                tree.xview_moveto(0)
                focused(name + "-table", tree)
                # A whole table can be wider than the outer viewport at 400%.
                # Show both ends of its real headings without resizing it.
                tree.xview_moveto(1)
                for viewport in viewports(tree):
                    viewport.canvas.xview_moveto(1)
                root.update()
                if tree.xview()[0] or any(page.canvas.xview()[0] for page in viewports(tree)):
                    take(name + "-table-right")
                tree.xview_moveto(0)

            def bottom(name, page):
                if page.canvas.yview()[1] < 1 or app.zoom.canvas.yview()[1] < 1:
                    page.canvas.yview_moveto(1)
                    app.zoom.canvas.yview_moveto(1)
                    root.update()
                    take(name + "-bottom")

            def guidance_bottom(name, widget):
                # The outer page's bottom includes navigation/footer content.
                # Reveal this text's last line instead of scrolling past it.
                pages = list(viewports(widget))
                rendered = widget.cget("font") or ttk.Style(root).lookup("TLabel", "font")
                line_height = font.Font(root=root, font=rendered).metrics("linespace")
                pages[0].canvas.yview_moveto(1)
                root.update()
                for page in pages[1:]:
                    canvas = page.canvas
                    end = widget.winfo_rooty() + widget.winfo_height() - canvas.winfo_rooty()
                    start = end - line_height
                    movement = start - 8 if start < 8 else max(0, end - canvas.winfo_height() + 8)
                    region = tuple(map(float, root.tk.splitlist(canvas.cget("scrollregion"))))
                    canvas.yview_moveto((canvas.canvasy(0) + movement - region[1]) / (region[3] - region[1]))
                    root.update()
                positions = []
                for page in pages:
                    canvas = page.canvas
                    end = widget.winfo_rooty() + widget.winfo_height() - canvas.winfo_rooty()
                    positions.append({"last_line": [end - line_height, end],
                                      "viewport_height": canvas.winfo_height(), "view": canvas.yview()})
                    if end - line_height < 0 or end > canvas.winfo_height():
                        raise AssertionError("Guidance last line is unreachable: " + json.dumps(positions))
                take(name)
                captures[-1]["last_line_visibility"] = positions

            def confirmation():
                # Exercise the Tk-owned dialog without invoking a real app action.
                checkpoint(f"opening fixture confirmation at {app.zoom.percent}%")
                title = "Fixture confirmation"

                def timeout():
                    errors.append("Confirmation capture did not finish within five seconds.")
                    root.destroy()

                def inspect():
                    for window in root.tk.splitlist(root.tk.call("winfo", "children", ".")):
                        if (str(root.tk.call("winfo", "toplevel", window)) != window or
                                root.tk.call("wm", "title", window) != title or
                                not root.tk.call("winfo", "ismapped", window)):
                            continue
                        take("confirmation-dialog")
                        children = [window]
                        while children:
                            child = children.pop()
                            if (root.tk.call("winfo", "class", child) in ("Button", "TButton") and
                                    root.tk.call(child, "cget", "-text") == "No"):
                                root.tk.call(child, "invoke")
                                checkpoint("fixture confirmation No invoked")
                                return
                            children.extend(root.tk.splitlist(root.tk.call("winfo", "children", child)))
                        raise RuntimeError("The fixture dialog has no No button.")
                    root.after(20, inspect)

                deadline = root.after(5000, timeout)
                root.after(20, inspect)
                accepted = messagebox.askyesno(title,
                    "This is a simulated confirmation for visual review.\n\n"
                    "Its text and buttons should follow the application zoom. "
                    "No settings will change and the PC will not suspend.", default="no", parent=root)
                root.after_cancel(deadline)
                if accepted:
                    raise AssertionError("The fixture dialog must be dismissed with No.")
                checkpoint("fixture confirmation returned No")

            table_metrics = []
            for percent in dict.fromkeys((100, app.zoom.tv, 200, 400)):
                checkpoint(f"applying {percent}% zoom")
                app.zoom.set_percent(percent)
                checkpoint(f"applied {percent}% zoom; settling current page")
                root.update()
                app.hub.select(app.home)
                app.controllers.new_controller()
                app.controllers.choose_model("ultimate-3-mode")
                reset_view(app.controllers.content)
                take("home-controller-catalog")
                app.controllers.forward()
                app.controllers.colorway.set("rare-40th")
                app.controllers.nickname.set("Fixture family room controller")
                app.controllers.color.set("blue")
                app.controllers.player.set("Player 1")
                reset_view(app.controllers.content)
                take("home-controller-identity")
                app.controllers.show_library()
                reset_view(app.controllers.content)
                take("home-saved-controllers")
                app.controllers.show_steam(fixture_profile)
                reset_view(app.controllers.content)
                take("home-steam-player-check")
                app.controllers.open_setup(clear=True)
                app.quick.go(0, check=False)
                app.quick.device_table.selection_remove(*app.quick.device_table.selection())
                app.quick.select_device()
                reset_view(app.quick.content)
                take("home-choose-adapter")
                app.quick.toggle_details()
                table_views("home-choose-adapter", app.quick.device_table)
                app.quick.toggle_details()
                app.quick.device_table.selection_set("1-11.2")
                app.quick.select_device()
                app.quick.go(1, check=False)
                reset_view(app.quick.content)
                take("home-disabled-wake")
                bottom("home-disabled-wake", app.quick.content)
                focused("home-disabled-wake-guidance", app.quick.wake.details)
                focused("home-disabled-wake-action", app.quick.next)
                focused("home-shutdown-power-on", app.quick.wake.power_on.toggle)
                app.quick.wake.power_on.toggle.invoke()
                focused("home-shutdown-power-on-guidance", app.quick.wake.power_on.detail)
                guidance_bottom("home-shutdown-power-on-bottom", app.quick.wake.power_on.detail)
                app.quick.wake.power_on.toggle.invoke()

                for title, page in app.pages.items():
                    checkpoint(f"opening Customize / {title} at {percent}%")
                    app.open_settings(title)
                    reset_view(page)
                    name = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
                    take("customize-" + name)
                    bottom("customize-" + name, page)
                    if title == "USB & receiver":
                        table_views("customize-" + name, app.usb)
                        focused("customize-usb-wake-action", app.wake_controls.toggle)
                        focused("customize-shutdown-power-on", app.wake_controls.power_on.toggle)
                    elif title == "Bluetooth":
                        table_views("customize-" + name, app.bt)
                        focused("customize-bluetooth-action", control(page, "Reconnect"))
                    elif title == "After resume":
                        focused("customize-after-resume-options", app.action)
                        focused("customize-after-resume-save", control(page, "Save settings"))
                    elif title == "Recovery":
                        focused("customize-recovery-save", control(page, "Save setup for login"))
                        focused("customize-recovery-status", control(page, "Check status"))
                    elif title == "Shortcut":
                        focused("customize-shortcut-options", app.shortcut_wizard.key)
                        focused("customize-shortcut-action", app.shortcut_wizard.existing)

                app.hub.select(app.home)
                app.quick.go(2, check=False)
                plan = quicksetup.Plan(port="1-11.2", identity="2dc8:2031", expected_id="2dc8:2031",
                                choices=(("1-11.2", "2dc8:2031"),
                                ("1-12", "2dc8:2031")), actions=["Fixture: configure the optional TV trigger."],
                                checks=["Simulated report. No desktop settings are changed."])
                with patch.object(quicksetup, "check", return_value=plan):
                    app.quick.check_tv()
                reset_view(app.quick.content)
                take("home-tv-setup")
                app.quick.toggle_technical()
                reset_view(app.quick.content)
                take("home-tv-technical-details")
                app.quick.toggle_technical()
                focused("home-selected-tv-device", app.quick.tv_device)
                focused("home-recommended-setup-action", app.quick.submit)
                app.quick.toggle_shortcut()
                reset_view(app.quick.content)
                take("home-inline-shortcut")
                bottom("home-inline-shortcut", app.quick.content)
                focused("home-inline-shortcut-options", app.quick.shortcut_setup.key)
                root.tk.call("ttk::combobox::Post", app.quick.shortcut_setup.key)
                try:
                    take("shortcut-dropdown")
                finally:
                    root.tk.call("ttk::combobox::Unpost", app.quick.shortcut_setup.key)
                focused("home-inline-shortcut-action", app.quick.shortcut_setup.existing)
                app.quick.shortcut_pane.pack_forget()
                app.quick.go(3, check=False)
                reset_view(app.quick.content)
                take("home-test-finish")
                focused("home-test-suspend-action", control(app.quick.test_page, "Try suspend"))
                focused("home-test-observation-actions", app.quick.outcomes.yes)
                app.quick.outcomes.move(1)
                app.quick.outcomes.answer("no")
                focused("home-test-trigger-guidance", app.quick.outcomes.feedback)
                app.quick.outcomes.move(1)
                focused("home-test-wake-instructions", app.quick.outcomes.instructions)
                app.quick.outcomes.answer("no")
                focused("home-test-wake-guidance", app.quick.outcomes.feedback)
                app.quick.outcomes.finish()
                focused("home-test-observation-summary", app.quick.outcomes.summary)
                focused("home-test-finish-action", app.quick.next)

                app.hub.select(app.help)
                app.help_tabs.select(app.overview)
                reset_view()
                take("troubleshoot-overview")
                focused("troubleshoot-repair-actions", control(app.fixes, "Review automatic setup"))
                app.help_tabs.select(app.setup.pane)
                reset_view(app.setup.pane)
                take("system-checks")
                bottom("system-checks", app.setup.pane)
                focused("system-check-actions", app.setup.check_btn)
                focused("system-checks-decky-actions", app.setup.plugin_guide_btn)
                app.show_guide()
                app.user_guide.show("Home")
                root.update()
                take("user-guide")
                app.user_guide.text.focus_force()
                root.update()
                take("user-guide-content")
                app.user_guide.jump.focus_force()
                root.update()
                take("user-guide-action")
                app.user_guide.window.destroy()
                confirmation()

                checkpoint(f"measuring tables at {percent}%")
                style = ttk.Style(root)
                table_metrics.append({"zoom_percent": percent,
                    "body_font": font.Font(root=root, font=style.lookup("Treeview", "font")).actual(),
                    "heading_font": font.Font(root=root, font=style.lookup("Treeview.Heading", "font")).actual(),
                    "row_height": style.lookup("Treeview", "rowheight"),
                    "tables": [{"widget": str(tree), "columns": {key: tree.column(key)
                                for key in tree.cget("columns")}} for tree in
                               (app.quick.device_table, app.usb, app.bt)]})
                checkpoint(f"completed {percent}% views and table measurements")
            # Exercise the unchanged-width disclosure case at the smallest
            # desktop size. Its requested height must enlarge the scroll region.
            checkpoint("reviewing narrow shutdown guidance")
            app.zoom.set_percent(100)
            root.geometry("760x610+0+0")
            app.hub.select(app.home)
            app.quick.go(1, check=False)
            card = app.quick.wake.power_on
            if not card.expanded:
                card.toggle.invoke()
            root.update()
            focused("home-shutdown-narrow-guidance", card.detail)
            guidance_bottom("home-shutdown-narrow-bottom", card.detail)
            narrow = {"window": root.winfo_geometry(), "expanded": card.expanded,
                      "guidance_bounds": card.detail.winfo_geometry(),
                      "guidance_requested": [card.detail.winfo_reqwidth(), card.detail.winfo_reqheight()],
                      "wraplength": card.detail.cget("wraplength"),
                      "canvas_bounds": app.quick.content.canvas.winfo_geometry(),
                      "scrollregion": app.quick.content.canvas.cget("scrollregion"),
                      "canvas_view": app.quick.content.canvas.yview()}
            (output / "power-on-narrow.json").write_text(json.dumps(narrow, indent=2) + "\n", encoding="utf-8")
            if card.detail.winfo_height() < card.detail.winfo_reqheight():
                raise AssertionError("Narrow shutdown guidance is clipped: " + json.dumps(narrow))
            if config_path.exists():
                raise AssertionError("GUI capture unexpectedly wrote application settings.")
            metadata = {"fixture_only": True, "hardware_tested": False, "source_commit": os.getenv("GITHUB_SHA"),
                        "screen_size": [root.winfo_screenwidth(), root.winfo_screenheight()],
                        "captures": captures, "table_metrics": table_metrics}
            (output / "review.json").write_text(json.dumps(metadata, indent=2, default=str) + "\n", encoding="utf-8")
            (output / "README.md").write_text(
                "# Desktop visual review\n\nActual Tk screenshots with simulated controllers and read-only fixture reports. "
                "Controller names and colors are saved only in a disposable fixture directory. "
                "No USB, Bluetooth, service, authentication or package operation ran. "
                "These images check presentation; they do not establish hardware compatibility.\n\n"
                + "\n".join(f"- [{item['file']}]({item['file']})" for item in captures) + "\n",
                encoding="utf-8")
        finally:
            checkpoint("destroying fixture root")
            try:
                root.destroy()
            except gui.tk.TclError:
                pass  # A bounded dialog timeout already destroyed the test root.
    print(f"Captured {len(captures)} real Tk views in {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for fixture-only GUI review artifacts")
    args = parser.parse_args()
    capture(args.output)


if __name__ == "__main__":
    main()
