"""Review, apply and verify a local Plasma controller setup."""
from argparse import Namespace
from dataclasses import dataclass, field, replace
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from . import compatibility, config, dependencies, display, doctor, pro3, reconnect, session, startup, usb, wake

PROTECT = ("Save your setup and repair it at desktop login. This restores saved preferences, "
           "enabled services and the PudgyPad shortcut after updates.")
RELOAD = "Reload your desktop service registrations so PudgyPad can start its saved controller service."
FEATURES = ("gui", "usb", "display")
DISPLAY_KEYS = ("WAKE_DISPLAY", "REFRESH_DISPLAY_DPMS", "REFRESH_DISPLAY_MODE")
SYSTEM_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)


@dataclass
class Plan:
    port: str = ""
    identity: str = ""
    expected_id: str = ""
    choices: tuple = ()
    packages: tuple = ()
    driver: bool = False
    watcher: bool = False
    pro3_layout: str = ""
    reload: bool = False
    previous_trigger: str = ""
    previous_port: str = ""
    trigger: str = "xbox"
    settings: dict = field(default_factory=dict)
    listener: bool = False
    protect: bool = False
    steam_available: bool = False
    changes: dict = field(default_factory=dict)
    units: dict = field(default_factory=dict)
    checks: list = field(default_factory=list)
    actions: list = field(default_factory=list)
    blockers: list = field(default_factory=list)

    @property
    def ready(self):
        return not self.blockers and not self.actions

    @property
    def instruction(self):
        if self.trigger == "connect":
            return "Turn your controller off and back on to test automatic TV refresh."
        return "Connect the controller, then tap Xbox/Guide/Home once to refresh the TV."

    def summary(self):
        lines = list(self.checks)
        if self.blockers:
            lines += ["", "Before continuing", *self.blockers]
        elif self.actions:
            lines += ["", "Proposed changes", *self.actions]
        else:
            lines += ["", "Ready to test. " + self.instruction]
        return "\n".join(lines)


_unit = session.unit_state


def _running(unit):
    return unit.get("ActiveState") == "active" and unit.get("UnitFileState") == "enabled"


def _wake_checks(plan, pad):
    try:
        shared = wake.shared_root(pad)
    except ERRORS:
        plan.checks.append("Could not verify shared hub wake. Review the connection in USB wake.")
        return
    if shared:
        hub = shared["hub"]
        if shared["state"] == "enabled":
            saved = "saved for reboots" if shared["managed"] else "no saved PudgyPad rule"
            plan.checks.append(f"Shared hub wake is enabled on {hub} ({saved}). Other devices on this hub "
                               "could wake the PC. Test wake from sleep separately.")
        elif shared["managed"]:
            plan.checks.append(f"Shared hub wake is saved but disabled on {hub}. Review it in USB wake.")
        else:
            plan.checks.append(f"Shared hub wake is off on {hub}. Review this optional setting in USB wake.")
    elif pad["wakeup"] in ("unsupported", "unavailable", "unreadable"):
        plan.checks.append("No readable USB wake switch for this receiver. Wake Linux first with a keyboard or power button.")
    elif pad["wakeup"] == "disabled":
        plan.checks.append("USB wake is off. Use the USB wake step on Home to change it.")
    else:
        plan.checks.append("Test suspend separately. A USB wake flag alone cannot confirm a hardware wake.")
    if any(p["wakeup"] == "disabled" and not (shared and p.get("kind") == "root") for p in pad["parents"]):
        plan.checks.append("An upstream wake flag is disabled. Review the path in USB wake. "
                           "PudgyPad leaves host controller settings unchanged.")


def _controller(plan, port):
    try:
        devices = usb.discover(all_devices=bool(plan.expected_id))
        pads = [d for d in devices if d["id"].startswith("2dc8:")]
    except ERRORS:
        plan.blockers.append("USB information unavailable. Run on the Linux desktop.")
        return
    plan.choices = tuple((d["port"], d["id"]) for d in pads)
    if plan.expected_id:
        if not port:
            plan.blockers.append("Choose your controller's adapter in Devices before setting up its TV controls.")
            return
        selected = next((d for d in devices if d["port"] == port), None)
        if not selected:
            plan.blockers.append("The selected adapter is no longer connected. Reconnect it, then check again.")
            return
        if selected["id"] != plan.expected_id:
            plan.blockers.append("A different device is now on the selected USB port. Return to Devices and choose your adapter again.")
            return
        if not selected["id"].startswith("2dc8:"):
            plan.blockers.append("TV refresh setup is available for 8BitDo USB receivers. Continue to testing for this adapter.")
            return
    if not port and len(pads) == 1:
        port = pads[0]["port"]
    pad = next((d for d in pads if d["port"] == port), None)
    if not pad:
        plan.blockers.append("Choose an 8BitDo USB port." if pads else
                             "Plug in the 8BitDo receiver and turn on the controller. "
                             "For Bluetooth, open Customize → Bluetooth.")
        return
    plan.port, plan.identity = port, reconnect.device_id(pad["id"])
    watcher = reconnect.inspect_unit()
    if (watcher["state"] == "pristine" and watcher["id"] == plan.identity
            and watcher.get("port") in (None, port)):
        plan.previous_trigger = watcher["trigger"]
        plan.previous_port = watcher.get("port") or ""
        if watcher["trigger"] == "connect":
            plan.trigger = "connect"
    plan.checks.append(f"8BitDo {plan.identity} on {port}  •  Receiver wake {pad['wakeup']}")
    model = compatibility.CATALOG.get(plan.identity)
    if model:
        plan.checks.append(f"Reported device • {model.name}. USB IDs can vary by mode.")
    _wake_checks(plan, pad)
    if plan.identity in pro3.IDS:
        try:
            plan.pro3_layout = pro3.saved(port, plan.identity)
            if plan.pro3_layout != "off":
                pro3.receiver(port, plan.identity)
                if not pro3.running(pro3.inspect(port, plan.identity)):
                    plan.blockers.append("The saved Pro 3 layout is inactive. Return to Connect and check again.")
                else:
                    plan.checks.append("Pro 3 Home shortcuts are active. Keep the existing TV watcher unchanged.")
                return
            plan.pro3_layout = ""
        except ERRORS as exc:
            plan.blockers.append(str(exc))
            return
    if pad["xpad_candidate"] and not pad["gamepads"]:
        plan.driver = True
        plan.actions.append("Load the system xpad driver. This may bind other Xbox controllers too.")
        if not shutil.which("pkexec", path=SYSTEM_PATH):
            plan.blockers.append("Desktop administrator approval is unavailable. Install or repair your distribution's "
                                 "polkit tools and authentication agent, reopen PudgyPad, then check again.")
        return
    try:
        paths = reconnect.identities(plan.identity, port) if pad["gamepads"] else ()
    except OSError:
        paths = ()
    if not any(reconnect._physical_port(path) == port for path in paths):
        plan.blockers.append("No physical joystick input on this port. Check controller power, XInput mode and joydev.")
    elif plan.trigger == "xbox":
        try:
            reconnect.check_guide(plan.identity, port)
        except ValueError as exc:
            plan.blockers.append(str(exc))
        else:
            plan.checks.append(f"Xbox/Guide/Home button detected. TV refresh follows this receiver on USB port {port}.")


def _services(plan):
    target = reconnect.DIRECTORY / reconnect.UNIT
    watcher = plan.units[reconnect.UNIT] = _unit(reconnect.UNIT)
    listener = plan.units[session.UNIT] = _unit(session.UNIT)
    if not watcher or not listener:
        plan.blockers.append("Sign in to a desktop with a running systemd user manager.")
        return
    watcher_blocked = False
    if plan.pro3_layout:
        watcher_blocked = True  # The independent Pro 3 service owns this gamepad.
    elif (target.is_symlink() or watcher.get("DropInPaths") or
            watcher.get("FragmentPath") not in (None, "", str(target)) or
            (target.exists() and not plan.previous_trigger)):
        plan.blockers.append("A different reconnect service exists. Review it in Customize → USB & receiver first.")
        watcher_blocked = True
    elif target.exists() != (watcher.get("LoadState") == "loaded"):
        if (target.exists() and plan.previous_trigger and watcher.get("LoadState") == "not-found"
                and watcher.get("ActiveState") in (None, "", "inactive", "failed")
                and watcher.get("UnitFileState") in (None, "", "disabled", "enabled")):
            plan.reload = True
            plan.actions.append(RELOAD)
        else:
            plan.blockers.append("The controller service and its saved file disagree. Review the service in "
                                 "Customize → USB & receiver before trying this setup again.")
            watcher_blocked = True
    if not watcher_blocked and (plan.previous_trigger != plan.trigger or plan.previous_port != plan.port
                                or not _running(watcher)):
        plan.watcher = True
        if plan.previous_trigger and not plan.previous_port:
            plan.actions.append(f"Limit the existing watcher to the receiver on USB port {plan.port}.")
        if plan.previous_trigger == "legacy":
            plan.actions.append("Replace the old watcher with the Xbox/Guide/Home button default.")
        when = "on reconnect" if plan.trigger == "connect" else "on the first standalone Xbox/Guide/Home tap"
        plan.actions.append(f"Start TV refresh at login. All screens turn off for two seconds {when}. "
                            "HDMI audio may briefly cut out.")
    elif not watcher_blocked:
        name = "Automatic reconnect" if plan.trigger == "connect" else "Xbox/Guide/Home button"
        plan.checks.append(f"{name} refresh is running and enabled at login.")

    settings = plan.settings = config.load()
    if config.CONFIG.is_symlink():
        plan.blockers.append("Settings use a symbolic link. Review the file before using Customize → After resume.")
    if any(settings[k] == "1" for k in DISPLAY_KEYS):
        plan.checks.append("Keeping your separate display action on resume. For only one refresh, "
                           "choose Leave screens unchanged under Customize → After resume.")
    client = settings["STEAM_CLIENT"]
    native = client != "flatpak" and shutil.which("steam")
    flatpak = client != "native" and shutil.which("flatpak") and doctor._query(
        "flatpak", "info", "--show-ref", session.FLATPAK_ID)
    plan.steam_available = bool(native or flatpak)
    if not plan.steam_available:
        plan.checks.append("Steam launcher unavailable. TV controls work independently.")
    hook = session.STEAM_HOOK
    if hook.is_file() and os.access(hook, os.X_OK):
        plan.checks.append("Keeping the existing Steam sleep hook.")
        if settings["OPEN_STEAM_BIG_PICTURE"] == "1":
            plan.changes["OPEN_STEAM_BIG_PICTURE"] = "0"
            plan.actions.append("Disable PudgyPad’s duplicate Big Picture request.")
    elif settings["OPEN_STEAM_BIG_PICTURE"] == "0":
        plan.checks.append("Big Picture is off in your settings. Keeping it off.")
    else:
        if not (native or flatpak):
            plan.checks.append("Selected Steam client unavailable. Skipping optional Big Picture setup.")
        elif listener.get("LoadState") != "loaded":
            plan.blockers.append("Install PudgyPad’s resume service or turn off Big Picture in Customize → After resume.")
        elif listener.get("DropInPaths"):
            plan.blockers.append("Review the customized resume service in Customize → After resume.")
        elif not _running(listener):
            if settings["REFRESH_DISPLAY_MODE"] == "1":
                plan.blockers.append("Review the saved HDMI mode change in Customize → After resume "
                                     "before enabling automatic resume actions. " + config.WARNING)
                return
            plan.listener = True
            plan.actions.append("Enable Big Picture after resume at login." +
                                (" Steam may start if closed." if settings["START_STEAM"] == "1"
                                 else " Leave Steam running."))
        else:
            plan.checks.append("Big Picture listener is running and enabled at login.")
    for name, needed in ((session.UNIT, plan.listener), (reconnect.UNIT, plan.watcher)):
        if not needed:
            continue
        unit = plan.units[name]
        if (unit.get("LoadState") != "not-found" and
                (unit.get("LoadState") != "loaded" or unit.get("UnitFileState") not in ("disabled", "enabled")
                 or unit.get("ActiveState") not in ("active", "inactive", "failed"))):
            page = "After resume" if name == session.UNIT else "USB & receiver"
            plan.blockers.append(f"Check the custom or transitional state of {name} in Customize → {page}.")


def check(port="", *, expected_id=""):
    """Build a read-only plan; guided callers pin the original port and USB ID."""
    if not isinstance(expected_id, str) or (expected_id and not usb.USB_ID.fullmatch(expected_id)):
        raise ValueError("The selected device identity is invalid. Return to Devices and choose the adapter again.")
    plan = Plan(port=port, expected_id=expected_id)
    if os.geteuid() == 0:
        plan.blockers.append("Run Quick setup as your regular desktop user.")
    plan.checks.append(f"{doctor._distribution()}  •  {doctor._desktop()}  •  "
                       + ("Wayland" if os.getenv("WAYLAND_DISPLAY") else "Check desktop session"))
    deps = dependencies.check(FEATURES)
    if deps["ready"]:
        plan.checks.append("Required tools installed.")
    elif deps["can_install"] and deps["packages"]:
        plan.packages = deps["packages"]
        plan.actions.append("Install system packages: " + ", ".join(plan.packages))
    else:
        packages = ", ".join(deps.get("packages", ()))
        plan.blockers.append("Required system tools are missing and automatic installation is unavailable. "
                             + (f"Install these packages with your distribution's software tools: {packages}. "
                                if packages else "Check your distribution's required tools. ")
                             + "Reopen PudgyPad after installation, then check again.")
    plasma = "display" in dependencies.features() and os.getenv("WAYLAND_DISPLAY")
    try:
        active = plasma and session.active_desktop()
    except ERRORS:
        active = False
    if not active:
        plan.blockers.append("Sign in locally to KDE Plasma on Wayland to set up TV refresh.")
    elif shutil.which("kscreen-doctor"):
        try:
            if not display.snapshot():
                raise RuntimeError("No active display found.")
        except ERRORS as exc:
            plan.blockers.append(f"Check your Plasma displays. {exc}")
        else:
            plan.checks.append("Plasma Wayland has an active display.")
    elif not plan.packages:
        plan.blockers.append("Check that kscreen-doctor is on your PATH.")
    _controller(plan, port)
    if plan.identity:
        _services(plan)
        if not os.path.lexists(startup.profile()) and not os.path.lexists(startup.launcher()):
            plan.protect = True
            plan.actions.append(PROTECT)
        else:
            try:
                plan.checks.append(startup.status())
            except ERRORS as exc:
                plan.checks.append(f"Review login repair in Customize → Recovery. {exc}")
    if plan.blockers and plan.packages:
        plan.checks.append("Missing packages: " + ", ".join(plan.packages))
    return plan


def _load_driver(plan):
    pad = usb.selected(plan.port)
    if pad["id"] != plan.identity or not pad["xpad_candidate"] or pad["gamepads"]:
        raise RuntimeError("The controller changed. Check again.")
    commands = [shutil.which(name, path=SYSTEM_PATH) for name in ("pkexec", "modprobe")]
    if not all(commands):
        raise RuntimeError("A required USB tool is now unavailable. Check again to review the setup before retrying.")
    subprocess.run([*commands, "xpad"], check=True, stdin=subprocess.DEVNULL)
    for _ in range(15):
        pad = usb.selected(plan.port)
        if pad["id"] != plan.identity:
            break
        if "xpad" in pad["drivers"] and pad["gamepads"]:
            return
        time.sleep(0.2)
    raise RuntimeError("Could not verify xpad and gamepad input. Check the receiver and try again.")


def _restore(name, unit, identity, previous_trigger, port=None, previous_port=None, trigger="xbox"):
    if name == reconnect.UNIT:
        current_unit = _unit(name)
        target = reconnect.DIRECTORY / name
        if (not current_unit or current_unit.get("DropInPaths")
                or current_unit.get("FragmentPath") not in (None, "", str(target))):
            raise RuntimeError("The controller service registration changed. Review it manually.")
        current = reconnect.inspect_unit()
        previous = (identity, previous_trigger, previous_port or None)
        intended = (identity, trigger, port)
        observed = (current["id"], current["trigger"], current.get("port"))
        if current["state"] != "missing" and (current["state"] != "pristine"
                                                or observed not in (previous, intended)):
            raise RuntimeError("The controller service changed elsewhere. Review it manually.")
    if unit.get("LoadState") == "not-found":
        if name != reconnect.UNIT:
            raise RuntimeError("A previously missing service changed. Review it manually.")
        if current["state"] != "missing":
            reconnect.control(Namespace(action="disable", apply=True))
        return
    if name == reconnect.UNIT:
        target = reconnect.DIRECTORY / name
        if current["state"] != "pristine":
            raise RuntimeError("The controller service changed. Review it manually.")
        if observed != previous:
            target.write_text(reconnect.unit_text(identity, previous_trigger, previous_port or None))
            reconnect.manager("daemon-reload")
    reconnect.manager("enable" if unit["UnitFileState"] == "enabled" else "disable", name)
    reconnect.manager("restart" if unit["ActiveState"] == "active" else "stop", name)


def _configure(plan):
    backup = None
    touched = []
    saved = None
    updates = {}
    if plan.watcher:
        updates["receiver"] = [plan.identity, plan.trigger, plan.port]
    if plan.listener:
        updates["listener"] = True
    if plan.changes:
        updates["settings"] = plan.changes
    try:
        with startup.track_change(**updates):
            if plan.changes:
                if config.CONFIG.exists():
                    with tempfile.NamedTemporaryFile(dir=config.CONFIG.parent, prefix="config.before-setup-",
                                                     delete=False) as copy:
                        copy.write(config.CONFIG.read_bytes())
                        backup = Path(copy.name)
                config.save(plan.changes, track=False)
                saved = config.CONFIG.read_bytes()
            if plan.listener:
                touched.append(session.UNIT)
                session.service("enable")
            if plan.watcher:
                touched.append(reconnect.UNIT)
                reconnect.control(Namespace(action="enable", apply=True, id=plan.identity,
                                            trigger=plan.trigger, port=plan.port))
            verified = check(plan.port, expected_id=plan.expected_id)
            if (verified.protect != plan.protect or verified.blockers or
                    verified.actions != ([PROTECT] if plan.protect else []) or verified.identity != plan.identity):
                raise RuntimeError("Post-install checks failed.\n" + verified.summary())
            if plan.protect:
                startup.enable(verified.units)
                verified.protect = False
                verified.actions.remove(PROTECT)
                verified.checks.append("Login repair enabled.")
            return verified
    except ERRORS + (KeyboardInterrupt,) as exc:
        failures = []
        if saved is not None:
            try:
                if config.CONFIG.is_symlink() or config.CONFIG.read_bytes() != saved:
                    raise RuntimeError("Settings changed elsewhere. Review the backup.")
                if backup:
                    os.replace(backup, config.CONFIG)
                else:
                    config.CONFIG.unlink()
            except ERRORS as rollback:
                failures.append(str(rollback))
        for name in reversed(touched):
            try:
                _restore(name, plan.units[name], plan.identity, plan.previous_trigger,
                         plan.port, plan.previous_port, plan.trigger)
            except ERRORS as rollback:
                failures.append(f"{name} — {rollback}")
        if failures:
            raise RuntimeError(f"{exc}\nRecovery incomplete. " + "\n".join(failures)) from exc
        raise


def _matches_changes(current, reviewed):
    """Only the actions already reviewed may reach the configuration transaction."""
    same = ("port", "identity", "expected_id", "reload", "protect", "settings", "trigger", "changes",
            "listener", "watcher", "pro3_layout", "units", "previous_trigger", "previous_port")
    return (not current.blockers and not current.packages and not current.driver
            and all(getattr(current, key) == getattr(reviewed, key) for key in same)
            and set(current.actions).issubset(reviewed.actions))


def _reload_services(reviewed):
    """Refresh a known saved watcher, without starting services or adopting edits."""
    reconnect.manager("daemon-reload")
    current = check(reviewed.port, expected_id=reviewed.expected_id)
    watcher = current.units.get(reconnect.UNIT, {})
    target = reconnect.DIRECTORY / reconnect.UNIT
    if (watcher.get("LoadState") != "loaded" or watcher.get("FragmentPath") != str(target)
            or watcher.get("DropInPaths") or watcher.get("UnitFileState") not in ("disabled", "enabled")
            or watcher.get("ActiveState") not in ("inactive", "failed")):
        raise RuntimeError("The saved controller service could not be verified after reloading. "
                           "Check again before retrying.\n" + current.summary())
    expected = replace(reviewed, reload=False,
                       actions=[action for action in reviewed.actions if action != RELOAD],
                       units={**reviewed.units, reconnect.UNIT: watcher})
    if not _matches_changes(current, expected):
        raise RuntimeError("The setup changed while service registrations were reloaded. "
                           "Review it again before applying.\n" + current.summary())
    return current


def apply(reviewed):
    if reviewed.blockers:
        raise ValueError("\n".join(reviewed.blockers))
    runtime = Path(os.getenv("XDG_RUNTIME_DIR") or Path.home() / ".cache")
    runtime.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (runtime / "button-buddy-setup.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another setup is running.") from exc
        if check(reviewed.port, expected_id=reviewed.expected_id) != reviewed:
            raise RuntimeError("The setup plan changed. Check again before applying.")
        if reviewed.ready:
            return reviewed
        if reviewed.packages:
            if not dependencies.install(FEATURES, reviewed.packages)["ready"]:
                raise RuntimeError("Required packages still missing. Check again to review the installation before retrying.")
        if reviewed.driver:
            _load_driver(reviewed)
        # Revalidate, configure and (if needed) roll back as one transaction.
        # Package installation and driver approval above do not hold this lock.
        with config.transaction():
            current = check(reviewed.port, expected_id=reviewed.expected_id)
            if not _matches_changes(current, reviewed):
                raise RuntimeError("Checks changed. Review again.\n" + current.summary())
            if current.reload:
                current = _reload_services(current)
            return _configure(current)


def _handle(args):
    plan = check(args.port)
    if args.apply and not plan.blockers:
        plan = apply(plan)
    print(plan.summary())
    return 1 if plan.blockers else 0


def register(commands):
    cmd = commands.add_parser("setup", help="configure Xbox/Guide/Home button TV refresh after a USB gamepad connects")
    cmd.add_argument("--port", default="", help="select one 8BitDo port from devices")
    mode = cmd.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="preview only (default)")
    mode.add_argument("--apply", action="store_true", help="approve packages, driver and login changes")
    cmd.set_defaults(handler=_handle)
