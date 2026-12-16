"""Command-line interface for PudgyPad."""
import argparse
from pathlib import Path
import subprocess
import sys

from . import APP_NAME, VERSION, api, bluetooth, cec, config, dependencies, display, doctor, hardware, pro3, quicksetup, reconnect, session, shortcut, startup, steam, usb, wake


def desktop(args):
    if not args.native:
        from .browser_launch import launch
        return launch(args)
    try:
        from .gui import launch
    except ImportError as exc:
        raise RuntimeError("Native desktop unavailable. Run 8bitdo-linux deps --features native-gui --apply "
                           f"to check Python Tk support. {exc}") from exc
    return launch(args)


def web_api(args):
    from .browser_api import main
    return main(args)


def web_service(args):
    from .web_service import main
    return main(args)


def web_stop(args):
    from .browser_launch import stop
    return stop(args)


def command_name():
    name = Path(sys.argv[0]).name
    return name if name in ("pudgypad", "button-buddy") else "8bitdo-linux"


def service(args):
    if args.command not in ("enable", "disable"):
        return session.service(args.command)
    with startup.track_change(listener=args.command == "enable"):
        return session.service(args.command)


def parser():
    app = argparse.ArgumentParser(prog=command_name(), description=f"{APP_NAME} — 8BitDo controller setup for couch gaming on Linux")
    app.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    commands = app.add_subparsers(dest="command", required=True)
    api.register(commands)
    settings = commands.add_parser("config", help="show settings or update KEY=value pairs")
    settings.add_argument("assignments", nargs="*", metavar="KEY=value")
    settings.add_argument("--accept-hdmi-risk", action="store_true", help=config.WARNING)
    settings.set_defaults(handler=config.configure)
    dependencies.register(commands)
    doctor.register(commands)
    hardware.register(commands)
    reconnect.register(commands)
    pro3.register(commands)
    quicksetup.register(commands)
    startup.register(commands)
    commands.add_parser("play", help="launch Steam Big Picture now").set_defaults(handler=steam.launch_now)
    for name, help_text in (("status", "inspect service and dependencies"), ("enable", "start at login and now"),
                            ("disable", "stop now and disable at login")):
        commands.add_parser(name, help=help_text).set_defaults(handler=service)
    commands.add_parser("resume", help="run configured actions now").set_defaults(handler=lambda _: session.resume())
    commands.add_parser("listen", help="run the logind listener in the foreground").set_defaults(handler=lambda _: session.listen())
    usb.register(commands)
    bluetooth.register(commands)
    wake.register(commands)
    display.register(commands)
    cec.register(commands)
    shortcut.register(commands)
    gui = commands.add_parser("gui", help="open the local browser app")
    gui.add_argument("--native", action="store_true", help="open the transitional native interface (requires Python Tk)")
    gui.set_defaults(handler=desktop)
    commands.add_parser("web-api", help="handle one local browser action as JSON").set_defaults(handler=web_api)
    commands.add_parser("web-service", help="run the private local browser service").set_defaults(handler=web_service)
    commands.add_parser("web-stop", help="stop the browser service after its work has finished").set_defaults(handler=web_stop)
    return app


def main():
    args = parser().parse_args()
    try:
        return args.handler(args) or 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"{command_name()}: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
