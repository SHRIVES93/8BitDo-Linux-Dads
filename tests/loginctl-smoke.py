"""Check real loginctl property selection against a private, fabricated login1 bus.

Run with /usr/bin/python3; Gio, dbus-run-session and loginctl are test dependencies.
The wrapper starts its own D-Bus session. No host login session, user service,
display or hardware is changed, and this does not establish RDP compatibility.
"""
import os
from pathlib import Path
import signal
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("Active", "Remote", "Type", "Desktop", "Display", "State")


def require(value, message):
    if not value:
        raise RuntimeError(message)


def check_private_bus():
    from gi.repository import Gio, GLib

    address = os.environ["DBUS_SESSION_BUS_ADDRESS"]
    connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    uid = os.getuid()
    sessions = [("1", uid, "fixture-user", "seat0", "/org/freedesktop/login1/session/_1"),
                ("2", uid, "fixture-user", "", "/org/freedesktop/login1/session/_2"),
                ("c1", uid + 1, "fixture-greeter", "seat0", "/org/freedesktop/login1/session/_c1")]
    desktop = {"Active": GLib.Variant("b", False), "Remote": GLib.Variant("b", False),
               "Type": GLib.Variant("s", "wayland"), "Desktop": GLib.Variant("s", "KDE"),
               "Display": GLib.Variant("s", ""), "State": GLib.Variant("s", "online"),
               "Leader": GLib.Variant("u", 100), "Class": GLib.Variant("s", "user"),
               "TTY": GLib.Variant("s", "tty1"), "IdleHint": GLib.Variant("b", False),
               "IdleSinceHintMonotonic": GLib.Variant("t", 0)}
    properties = {sessions[0][4]: desktop,
                  sessions[1][4]: dict(desktop, Type=GLib.Variant("s", "unspecified"),
                                       Class=GLib.Variant("s", "manager"),
                                       Active=GLib.Variant("b", True), State=GLib.Variant("s", "active")),
                  sessions[2][4]: dict(desktop, Class=GLib.Variant("s", "greeter"))}

    def dispatch(bus, message, incoming, _data):
        if not incoming or message.get_message_type() != Gio.DBusMessageType.METHOD_CALL:
            return message
        interface, member, path = message.get_interface(), message.get_member(), message.get_path()
        body = None
        if interface == "org.freedesktop.login1.Manager" and path == "/org/freedesktop/login1":
            if member == "ListSessions":
                body = GLib.Variant("(a(susso))", (sessions,))
            elif member == "GetSession":
                session_id = message.get_body().unpack()[0]
                record = next((item for item in sessions if item[0] == session_id), None)
                if record:
                    body = GLib.Variant("(o)", (record[4],))
        elif interface == "org.freedesktop.DBus.Properties" and member == "GetAll" and path in properties:
            # loginctl requests all interfaces with an empty interface name.
            # Reply explicitly instead of relying on Gio's property dispatcher.
            body = GLib.Variant("(a{sv})", (properties[path],))
        if body is None:
            # Newer loginctl tries ListSessionsEx first, then falls back to
            # ListSessions on UnknownMethod, as it does with an older logind.
            reply = message.new_method_error_literal("org.freedesktop.DBus.Error.UnknownMethod",
                                                     "The private fixture does not implement this method.")
        else:
            reply = message.new_method_reply()
            reply.set_body(body)
        bus.send_message(reply, Gio.DBusSendMessageFlags.NONE)
        return None

    # Gio invokes message filters on its D-Bus worker thread. The main thread
    # can run real loginctl subprocesses without a second event-loop fixture.
    filter_id = connection.add_filter(dispatch, None)
    try:
        owned = connection.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
            "org.freedesktop.DBus", "RequestName", GLib.Variant("(su)", ("org.freedesktop.login1", 0)),
            GLib.VariantType("(u)"), Gio.DBusCallFlags.NONE, 5000, None)
        require(owned.unpack() == (1,), "The private login1 fixture did not acquire its bus name.")
        # This child process alone redirects loginctl to the private bus.
        os.environ.update({"DBUS_SYSTEM_BUS_ADDRESS": address, "XDG_CURRENT_DESKTOP": "KDE",
                           "KDE_FULL_SESSION": "true", "XDG_SESSION_TYPE": "wayland",
                           "XDG_SESSION_ID": "1", "WAYLAND_DISPLAY": "wayland-1", "DISPLAY": ":0"})

        def query(*arguments):
            result = subprocess.run(["loginctl", "show-session", "1", *arguments],
                                    capture_output=True, text=True, check=True, timeout=5)
            return result.stdout.strip()

        require(query("--property=" + ",".join(FIELDS)) == "",
                "Review the regression fixture: loginctl now accepts comma-separated property names.")
        selected = dict(line.split("=", 1) for line in
                        query(*(f"--property={name}" for name in FIELDS)).splitlines())
        expected = {"Active": "no", "Remote": "no", "Type": "wayland", "Desktop": "KDE", "State": "online"}
        require(all(selected.get(key) == value for key, value in expected.items()) and
                set(selected).issubset(FIELDS), "Real loginctl did not return the separately selected session fields.")
        print("Real loginctl: comma selection returned no fields; repeated property options returned session fields.")

        sys.path.insert(0, str(ROOT / "src"))
        from button_buddy import session

        problem = session.desktop_problem(require_active=False)
        require(problem is None, f"An inactive online KDE session could not open the browser: {problem}")
        require("not in the foreground" in (session.desktop_problem() or ""),
                "The inactive desktop was allowed to perform actions requiring an active session.")
        desktop["Active"] = GLib.Variant("b", True)
        require(session.desktop_problem() is None, "The active matching desktop was rejected.")
        desktop["Remote"] = GLib.Variant("b", True)
        require("No local graphical session" in (session.desktop_problem(require_active=False) or ""),
                "A remote logind session was accepted as a local desktop.")
        desktop.update(Active=GLib.Variant("b", False), Remote=GLib.Variant("b", False),
                       State=GLib.Variant("s", "closing"))
        require("could not be confirmed as logged in" in (session.desktop_problem(require_active=False) or ""),
                "A closing inactive session was allowed to open the browser.")
        print("Production desktop guard passed with real loginctl and fabricated active/inactive/remote/closing sessions.")
        print("No live graphical session, RDP connection, display or controller hardware was tested.")
    finally:
        connection.remove_filter(filter_id)
        connection.close_sync(None)


def main():
    if sys.argv[1:] == ["--private-bus"]:
        check_private_bus()
        return
    require(not sys.argv[1:], "Run this check without arguments; it creates its own private D-Bus session.")
    child = subprocess.Popen(["dbus-run-session", "--", sys.executable, "-B", str(Path(__file__).resolve()),
                              "--private-bus"], start_new_session=True)
    try:
        status = child.wait(timeout=45)
        require(status == 0, f"The private loginctl integration check exited with status {status}.")
    finally:
        if child.poll() is None:
            # Bound cleanup to this fixture's process group, including its bus.
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=3)


if __name__ == "__main__":
    main()
