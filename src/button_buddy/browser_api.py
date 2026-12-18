"""Bounded browser requests over the existing normal-user application modules.

The local HTTP service runs one request per child process. This module owns no
socket, authentication, worker lifetime or arbitrary command dispatcher. Reviewed
plans are rebuilt from live state; a browser never supplies executable plans.
"""
from argparse import Namespace
from contextlib import nullcontext, redirect_stdout
from dataclasses import asdict, is_dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from uuid import UUID

from . import (VERSION, api, bluetooth, config, console_setup, controller_catalog, controller_profiles, decky,
               dependencies, display, doctor, firmware, operations, plex, power_on, pro3, pro3_test, quicksetup, quiver,
               reconnect, session, shortcut, startup, steam, usb, verification, wake, wake_research)

API_VERSION = 1
MAX_REQUEST = 16384
READ_ACTIONS = frozenset({
    "status", "operation_status", "operation_list", "catalog", "profiles", "devices", "bluetooth_devices",
    "firmware_check", "pro3_check", "settings_get", "display_modes", "display_diagnose", "display_cycle_preview",
    "setup_check", "wake_preview", "console_check", "plex_check", "quiver_layout",
    "dependencies_check", "shortcut_inspect", "verification_history", "support_report",
    "system_checks", "decky_check", "power_on", "wake_research", "recovery_status",
})
MUTATION_ACTIONS = frozenset({
    "settings", "listener", "receiver", "startup", "refresh_display", "open_desktop",
    "pro3_apply", "pro3_test", "profile_save", "profile_delete", "profile_steam_player", "setup_apply", "wake_apply", "console_apply",
    "plex_apply", "settings_save", "display_cycle", "bluetooth_power_on", "bluetooth_scan",
    "bluetooth_connect", "bluetooth_wake",
    "shortcut_install", "shortcut_remove", "shortcut_prepare", "steam_launch", "steam_controller_settings",
    "suspend", "resume_test", "verification_record", "dependencies_install",
})
BOOKKEEPING_ACTIONS = frozenset({"operation_ack"})
ACTIONS = READ_ACTIONS | MUTATION_ACTIONS | BOOKKEEPING_ACTIONS
_ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)
_HASH = re.compile(r"[0-9a-f]{64}")
_ADAPTER = re.compile(r"hci[0-9]{1,8}")
_FEATURES = frozenset({"core", "gui", "bluetooth", "usb", "display", "native-gui", "pro3"})
RequestError = api.RequestError
_keys = api._keys
_boolean = api._boolean
_confirm = api._confirm


def _error(code, message):
    return {"api_version": API_VERSION, "ok": False,
            "error": {"code": code, "message": str(message)[:2000]}}


def _text(value, name, maximum=128, *, empty=False):
    if (not isinstance(value, str) or len(value) > maximum
            or (not value and not empty) or (value and not value.isprintable())):
        raise RequestError("invalid_request", f"Provide a valid {name}.")
    return value


def _revision(value):
    if not isinstance(value, str) or not _HASH.fullmatch(value):
        raise RequestError("invalid_request", "Reload the current revision before saving.")
    return value


def _identifier(value):
    try:
        if not isinstance(value, str) or str(UUID(value)) != value:
            raise ValueError
    except (ValueError, AttributeError):
        raise RequestError("invalid_request", "Choose a valid controller label ID.") from None
    return value


def _normal_user():
    if os.geteuid() == 0 or os.getuid() != os.geteuid():
        raise RequestError("wrong_user", "Run PudgyPad as your normal desktop user, without sudo.")


def _json(value):
    """Normalize trusted backend tuples, dataclasses and paths for hashing."""
    def convert(item):
        if isinstance(item, Path):
            return str(item)
        if isinstance(item, bytes):
            # Wake records carry the exact owned rule bytes. Include their
            # digest in a review without exposing rule contents to the client.
            return {"sha256": hashlib.sha256(item).hexdigest()}
        if is_dataclass(item):
            return asdict(item)
        raise TypeError("Unsupported backend response value.")
    return json.loads(json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                                default=convert))


def _environment():
    return {"version": VERSION, "uid": os.geteuid(), "desktop": doctor._desktop(),
            "session": {key: os.environ.get(key, "") for key in (
                "XDG_SESSION_ID", "XDG_SESSION_TYPE", "DISPLAY", "WAYLAND_DISPLAY")}}


def _fingerprint(action, value):
    data = {"api_version": API_VERSION, "action": action, "environment": _environment(), "value": value}
    return hashlib.sha256(json.dumps(_json(data), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _review(actual, reviewed):
    if not isinstance(reviewed, str) or not _HASH.fullmatch(reviewed):
        raise RequestError("review_required", "Check and review this action before applying it.")
    if actual != reviewed:
        raise RequestError("review_changed", "The selected device, settings or proposed changes changed. Check again and review the new plan.")


def _binding(value):
    try:
        result = controller_profiles._binding(value)
    except controller_profiles.ProfileError as exc:
        raise RequestError("invalid_request", str(exc)) from None
    if result is None:
        raise RequestError("invalid_request", "Choose one exact detected connection.")
    return result


def _usb_device(binding):
    if binding["kind"] != "usb":
        raise RequestError("invalid_request", "Choose the USB receiver or matched Bluetooth USB adapter for this action.")
    try:
        device = usb.selected(binding["port"], all_devices=True)
    except ValueError:
        raise RequestError("device_changed", "The selected USB connection is no longer available. Refresh devices.") from None
    if device["id"] != binding["id"]:
        raise RequestError("device_changed", "A different device is now on this USB port. Refresh devices and select it explicitly.")
    return dict(device, wake_policy=wake.status(device), target=binding)


def _resolve_target(value):
    """Re-derive the native verification target, never trust client metadata."""
    binding = _binding(value)
    if binding["kind"] == "usb":
        device = _usb_device(binding)
        adapter = device
        key = device["port"]
        kind = device.get("kind", "usb")
        port, identity, radio = device["port"], device["id"], ""
    else:
        device = next((item for item in bluetooth.connected_controllers()
                       if item["adapter"] == binding["adapter"] and item["address"] == binding["address"]), None)
        if device is None:
            raise RequestError("device_changed", "The selected Bluetooth controller is no longer connected on this adapter. Refresh devices.")
        key = "bluetooth:" + binding["adapter"] + ":" + binding["address"]
        kind, radio = "bluetooth-controller", binding["adapter"]
        port, identity = device.get("usb_port", ""), device.get("usb_id", "")
        adapter = None
        if port and identity:
            adapter = _usb_device({"kind": "usb", "port": port, "id": identity})
            if adapter.get("kind") != "bluetooth":
                raise RequestError("device_changed", "The controller's USB radio changed. Refresh devices.")
    hubs = [(parent["port"], parent["id"]) for parent in
            (adapter["wake_policy"].get("parents", adapter.get("parents", [])) if adapter else [])
            if parent.get("kind") == "hub" and parent.get("editable", True)
            and parent.get("wakeup") in ("enabled", "disabled")]
    target = {"key": key, "kind": kind, "port": port, "id": identity, "adapter": radio,
              "name": device.get("name") or "USB device", "hubs": hubs}
    if binding["kind"] == "bluetooth":
        target["wake_allowed"] = device.get("wake_allowed")
    return target


def _devices(all_devices=False):
    result = {"usb": [], "bluetooth": [], "shared_hubs": [], "problems": []}
    try:
        for device in usb.discover(all_devices=all_devices):
            binding = {"kind": "usb", "port": device["port"], "id": device["id"]}
            result["usb"].append(dict(device, target=binding, wake_policy=wake.status(device)))
    except _ERRORS as exc:
        result["problems"].append("USB devices could not be read: " + str(exc))
    try:
        result["shared_hubs"] = wake.helper.shared_hubs(problems=result["problems"])
    except _ERRORS as exc:
        result["problems"].append("Shared hub settings could not be read: " + str(exc))
    try:
        for device in bluetooth.connected_controllers():
            binding = {"kind": "bluetooth", "adapter": device["adapter"], "address": device["address"]}
            radio = next((item for item in result["usb"] if item["port"] == device.get("usb_port")
                          and item["id"] == device.get("usb_id") and item.get("kind") == "bluetooth"), None)
            result["bluetooth"].append(dict(device, target=binding, kind="bluetooth-controller",
                                             wake_target=radio["target"] if radio else None))
    except _ERRORS as exc:
        result["problems"].append("Bluetooth controllers could not be read: " + str(exc))
    return result


def _catalog(query, verified=None):
    def record(item):
        for picture in (item, *item["colorways"]):
            if picture["image"]:
                picture["image"] = "/" + picture["image"]
        return item
    return {"controllers": [record(item) for item in controller_catalog.search(query, verified)],
            "unknown": record(controller_catalog.get("unknown")), "colors": controller_profiles.COLORS}


def _profiles():
    profiles, revision = controller_profiles.snapshot()
    return {"profiles": profiles, "revision": revision}


def _profile_save(parameters):
    _keys(parameters, ("changes", "revision"), ("id", "confirm"))
    changes = parameters["changes"]
    if not isinstance(changes, dict) or not changes or set(changes) - controller_profiles.EDITABLE:
        raise RequestError("invalid_request", "Choose supported controller label fields.")
    if "id" in parameters:
        _identifier(parameters["id"])
    _revision(parameters["revision"])
    if ("model_id" in changes and changes["model_id"] != controller_catalog.LEGACY_RARE
            and controller_catalog.get(changes["model_id"])["id"] != changes["model_id"]):
        raise RequestError("invalid_request", "Choose a catalog model or the unknown model.")
    if "confirm" in parameters:
        _boolean(parameters, "confirm")
    if controller_profiles.automation_enabled(changes):
        _confirm(parameters)
    if changes.get("binding") is not None:
        _resolve_target(changes["binding"])
    profile, revision = controller_profiles.save(changes, profile_id=parameters.get("id"),
                                                expected_revision=parameters["revision"])
    message = ("Controller preferences saved." if controller_profiles.OPTIONS.intersection(changes)
               else "Controller label saved.")
    return {"profile": profile, "revision": revision, "message": message}


def _pro3_check(binding):
    port, identity = binding["port"], binding["id"]
    state = pro3.inspect(port, identity)
    result = {"current": state["current"], "running": pro3.running(state), "source": "",
              "problem": "", "needs_evdev": False, "choices": {}}
    # Remote Desktop can show the wizard while the local greeter has input access.
    problem = session.desktop_problem()
    if problem:
        result["problem"] = f"{problem} At the PC, return to your desktop and choose Check again."
        return state, result, None
    receiver = f"Pro 3 · USB {port} · {identity}"
    if state["current"] != "off":
        result["choices"]["off"] = {
            "summary": f"{receiver}\nStop the virtual gamepad and remove its login service. "
                       "Keep USB wake and other controllers unchanged.",
            "review": _fingerprint("pro3_off", [binding, state])}
    try:
        node = pro3.receiver(port, identity)
        tools = dependencies.check(["pro3"])
        if not tools["ready"]:
            # The pro3 group also checks the core desktop tools.
            if {"evdev", "python-evdev", "python3-evdev"}.intersection(tools["packages"]):
                result["needs_evdev"] = True
                raise ValueError("PudgyPad needs Python evdev to use this layout.")
            raise ValueError("Check the background helpers in Help & recovery. " + tools["summary"])
        result["source"] = pro3.pro3_input.probe(node, port, identity)
        if not api._display_available():
            raise ValueError("Home shortcuts need KDE Plasma on Wayland with kscreen-doctor.")
    except _ERRORS as exc:
        result["problem"] = str(exc)
        result["running"] = False
        return state, result, None
    if state["active"] and not result["running"]:
        result["problem"] = state["status"] or "Waiting for the selected gamepad."
    for layout, name in pro3.LAYOUTS.items():
        buttons = "B on the bottom, X on top" if layout == "switch" else "B on the right, X on the left"
        result["choices"][layout] = {
            "review": _fingerprint("pro3_" + layout, [binding, state, node, result["source"]]),
            "summary": f"{receiver}\n{name} layout · {buttons}.\n"
                       "At login and reconnect, route this gamepad through an Xbox-compatible virtual pad. "
                       "Steam may still see the original via raw HID. Rumble, gyro and extra buttons are not forwarded.\n"
                       "Home + B suspends the PC immediately. Home + X refreshes all screens for two seconds "
                       "and requests Big Picture according to your Steam settings. The first solo Home tap also "
                       "refreshes the screens. HDMI audio may pause. USB wake is separate."}
    if result["running"]:
        probe = pro3_test.Probe(state["pid"], node, port, identity, state["current"])
        test = probe.query()
        if test is not None:
            result.update(_test_status(result, probe, test))
            return state, result, probe
    return state, result, None


def _test_status(result, probe, test):
    layout_review = result["choices"][result["current"]]["review"]
    return {"test": test, "test_review": _fingerprint("pro3_test", [layout_review, probe.challenge.hex()])}


def _pro3(action, parameters):
    fields = {"pro3_check": ("target",), "pro3_apply": ("target", "layout", "review", "confirm"),
              "pro3_test": ("target", "review", "confirm")}
    _keys(parameters, fields[action])
    binding = _binding(parameters["target"])
    if binding["kind"] != "usb" or binding["id"] not in pro3.IDS:
        raise RequestError("invalid_request", "Select the active Pro 3 2.4 GHz USB receiver.")
    if action == "pro3_check":
        return _pro3_check(binding)[1]
    _confirm(parameters)
    api._require_graphical()
    with config.transaction():
        state, result, probe = _pro3_check(binding)
        if result.get("test", {}).get("ready"):
            raise RequestError("test_running", "Wait until the current button test finishes.")
        if action == "pro3_test":
            if probe is None:
                raise RequestError("device_changed", result["problem"] or
                                   "Check the running Pro 3 layout before testing buttons.")
            _review(result["test_review"], parameters["review"])
            test = probe.query(start=True)
            if not test or not test["ready"]:
                raise RequestError("test_unavailable", "Test not confirmed. Release all buttons and check again.")
            return {"message": "Button test requested. Follow the live status in Connect.",
                    **_test_status(result, probe, test)}
        layout = parameters["layout"]
        if layout not in ("switch", "xinput", "off"):
            raise RequestError("invalid_request", "Choose Nintendo Switch Pro, XInput or off.")
        choice = result["choices"].get(layout)
        if not choice:
            raise RequestError("device_changed", result["problem"] or "Check the receiver again.")
        _review(choice["review"], parameters["review"])
        pro3.apply(binding["port"], binding["id"], layout, state)
        return _pro3_check(binding)[1]


def _console_option(feature, problem=None):
    plan = ({"state": "unavailable", "detail": problem} if problem else console_setup.inspect(feature))
    option = {"id": feature, "state": plan["state"], "detail": plan["detail"],
              "review": _fingerprint("console_" + feature, plan)}
    return plan, option


def _console(action, parameters):
    if action == "console_check":
        _keys(parameters, ())
        problem = session.desktop_problem()
        return {"options": [_console_option(feature, problem)[1] for feature in console_setup.FEATURES]}
    _keys(parameters, ("feature", "undo", "review", "confirm"), ("accept_risk",))
    _confirm(parameters)
    feature = parameters["feature"]
    if feature not in console_setup.FEATURES:
        raise RequestError("invalid_request", "Choose a Console setup option.")
    undo = _boolean(parameters, "undo")
    if feature in ("lock", "login") and not undo:
        if parameters.get("accept_risk") is not True:
            raise RequestError("confirmation_required", "Acknowledge the risk of access to your account first.")
    elif "accept_risk" in parameters:
        raise RequestError("invalid_request", "Review only the selected Console setup option.")
    with config.transaction():
        api._require_graphical()
        plan, option = _console_option(feature)
        _review(option["review"], parameters["review"])
        return {"message": console_setup.apply(feature, plan, undo)}


def _plex(action, parameters):
    if action == "plex_check":
        _keys(parameters, (), ("account",))
    else:
        _keys(parameters, ("feature", "account", "undo", "review", "confirm"))
        _confirm(parameters)
    account = parameters.get("account", "")
    if not isinstance(account, str) or (account and not re.fullmatch(r"[1-9][0-9]{0,9}", account)):
        raise RequestError("invalid_request", "Choose a listed Steam account.")

    if action == "plex_check":
        problem = session.desktop_problem()
        if problem:
            return dict(accounts=[], account="", problem=problem, running=False, options=[])
        plan = plex.inspect(account)
        options = [{"id": key, "state": item["state"], "detail": item["detail"],
                    "review": _fingerprint("plex_" + key, plan)}
                   for key, item in plan["options"].items()]
        return {key: plan[key] for key in ("accounts", "account", "running", "problem")} | {"options": options}

    feature = parameters["feature"]
    if feature not in ("install", "shortcut", "art", "layout"):
        raise RequestError("invalid_request", "Choose a Plex setup option.")
    undo = _boolean(parameters, "undo")
    # Flatpak downloads do not need to hold the desktop settings lock.
    with (nullcontext() if feature == "install" else config.transaction()):
        api._require_graphical()
        plan = plex.inspect(account)
        if account != plan["account"]:
            raise RequestError("review_changed", "Recheck Plex and choose a Steam account.")
        _review(_fingerprint("plex_" + feature, plan), parameters["review"])
        return {"message": plex.apply(plan, feature, undo)}


def _setup_plan(target):
    binding = _binding(target)
    selected = _resolve_target(binding)
    if binding["kind"] != "usb" or selected["kind"] == "bluetooth" or not selected["id"].startswith("2dc8:"):
        plan = quicksetup.Plan(port=selected["port"], expected_id=selected["id"], blockers=[
            "Automatic TV setup needs an 8BitDo USB receiver with physical gamepad input. "
            "Keep this device's USB wake choice and test its supported functions; the manual shortcut is available separately."])
    else:
        plan = quicksetup.check(binding["port"], expected_id=binding["id"])
        if plan.identity and (plan.port, plan.identity) != (binding["port"], binding["id"]):
            raise RequestError("device_changed", "Setup did not match the selected USB connection. Refresh devices.")
    review = _fingerprint("setup", {"target": binding, "selected": selected, "plan": asdict(plan)})
    return plan, {"target": binding, "review": review, "ready": plan.ready, "checks": plan.checks,
                  "actions": plan.actions, "blockers": plan.blockers, "summary": plan.summary(),
                  "instruction": plan.instruction, "pro3_layout_saved": bool(plan.pro3_layout)}


def _wake_plan(parameters):
    binding = _binding(parameters["target"])
    if binding["kind"] != "usb":
        raise RequestError("invalid_request", "Choose the matched USB adapter to review wake settings.")
    undo = parameters.get("undo", False)
    if type(undo) is not bool:
        raise RequestError("invalid_request", "undo must be true or false.")
    state = parameters["state"]
    if state not in ("enabled", "disabled"):
        raise RequestError("invalid_request", "Choose enabled or disabled USB wake.")
    persistent, parents = _boolean(parameters, "persistent"), _boolean(parameters, "parents")
    if (undo and (persistent or parents)) or (state == "disabled" and parents):
        raise RequestError("invalid_request", "Restore uses no persistence or hub choices; hubs can only be enabled with the device.")
    receiver_only = _boolean(parameters, "receiver_only") if "receiver_only" in parameters else False
    if receiver_only and (undo or persistent or parents or state != "enabled"):
        raise RequestError("invalid_request", "A receiver test can only enable temporary wake on one receiver.")
    device = None if undo else _usb_device(binding)
    if receiver_only:
        policy = device["wake_policy"]
        if (binding["id"] not in pro3.IDS or device["name"].casefold() != "8bitdo pro 3 receiver"
                or device["kind"] not in ("controller", "receiver")
                or device["wakeup"] != "disabled" or not policy["manageable"] or policy["managed"]):
            raise RequestError("device_changed", "Check the Pro 3 receiver again. A test needs an unused, disabled wake switch.")
    args = Namespace(port=binding["port"], identity=binding["id"], undo=undo,
                     state=None if undo else state, persist=persistent, parents=parents, graphical=True, apply=True)
    request = wake._request(args)
    if receiver_only:
        # Recheck inside the privileged transaction too. Never replace a saved
        # policy, which could implicitly restore other devices on a shared hub.
        request["replace"] = False
    plan = wake.helper.plan(request)
    actual = {"state": device.get("wakeup"), "parents": device.get("parents"),
              "policy": device.get("wake_policy")} if device else None
    review = _fingerprint("wake", {"plan": plan, "observed": actual})
    public = {"action": request["action"], "port": request["port"], "id": request["identity"],
              "state": request["state"], "persistent": request["persistent"], "parents": request["parents"],
              "topology": request["topology"], "recovery": bool(plan.get("recovery")),
              "changes": [{"port": node.port, "id": node.identity, "state": state}
                          for node, state in plan["changes"]]}
    return args, request, plan, {"target": binding, "review": review, "summary": wake.helper.describe(plan), "plan": public}


def _authorize_wake(request):
    installed = wake._installed_helper(True)
    wake._authorize([wake._binary("python3"), "-I", "-S", str(installed)], True,
                    json.dumps(request, sort_keys=True).encode("ascii"))


def _shared_wake(parameters, apply):
    """A root has one policy regardless of the number of receivers on it."""
    undo = "undo" in parameters
    required = ("shared_hub", "undo" if undo else "target")
    _keys(parameters, required + (("review", "confirm") if apply else ()))
    if apply:
        _confirm(parameters)
        api._require_graphical()
    key = _text(parameters["shared_hub"], "shared USB hub")
    if undo:
        if parameters["undo"] is not True:
            raise RequestError("invalid_request", "Choose restore to remove a shared hub setting.")
        request = wake.helper.shared_request(key)
    else:
        binding = _binding(parameters["target"])
        device = _usb_device(binding)
        if (device["port"] != binding["port"] or device["kind"] not in ("controller", "receiver")
                or device["name"].casefold() not in wake.helper._SHARED_PRODUCTS.get(binding["id"], ())):
            raise RequestError("device_changed", "Select the directly connected 8BitDo receiver again.")
        if binding["id"] in wake.helper._ADAPTER_PRODUCTS and not device["gamepads"]:
            raise RequestError("device_changed", "Reconnect the controller to the adapter and check for input.")
        request = wake.helper.shared_request(key, binding["port"], binding["id"])
        if "product" in request and request["product"] != device["name"].casefold():
            raise RequestError("device_changed", "The adapter changed. Refresh devices and review again.")
    hub, original = request["hub"], request["original"]
    review = _fingerprint("shared_hub", request)
    if not apply:
        summary = (f"Remove PudgyPad’s startup rule for {hub} and restore wake to {original}."
                   if undo else
                   f"{device['name']} on {request['port']} · {request['identity']}. Wake on {hub} is {request['state']}. "
                   f"Enable it now and after reboot. Restore returns wake to {original}.")
        return {"review": review, "summary": summary, "plan": request}
    _review(review, parameters["review"])
    _authorize_wake(request)
    verified = wake.helper.shared_verified(request)
    message = (f"Removed the shared hub rule and restored {hub} to {original}."
               if undo else f"Wake is enabled on {hub} across reboots. Test waking the PC from sleep.")
    if not verified:
        message = "Could not verify the shared hub and its startup rule. Refresh devices and check again."
    return {"verified": verified, "message": message, "plan": request}


def _wake_apply(parameters):
    _keys(parameters, ("target", "state", "persistent", "parents", "review", "confirm"), ("undo", "receiver_only"))
    _confirm(parameters)
    api._require_graphical()
    _args, request, plan, reviewed = _wake_plan(parameters)
    _review(reviewed["review"], parameters["review"])
    if request["action"] != "undo" or plan["old"]:
        _authorize_wake(request)
    observed = None
    problem = ""
    try:
        observed = _usb_device(parameters["target"])
        policy = observed["wake_policy"]
        if request["action"] == "set":
            matched = (observed["wakeup"] == request["state"] and not policy.get("reason")
                       and policy.get("managed") and policy.get("managed_identity") == request["identity"]
                       and policy.get("saved_state") == request["state"]
                       and policy.get("persistent") == request["persistent"])
            if request["parents"]:
                hubs = [node for node in policy.get("parents", []) if node.get("editable")]
                matched = (matched and policy.get("include_parents")
                           and [[node["port"], node["id"]] for node in hubs] == request["topology"]
                           and all(node["wakeup"] == "enabled" for node in hubs))
            if not matched:
                problem = "The saved USB wake settings could not be verified. Refresh devices and review the selected path."
        elif policy.get("managed"):
            problem = "A managed wake policy remains. Refresh and review recovery before retrying."
    except _ERRORS as exc:
        # Restore can legitimately remove an unplugged or replaced device's
        # old policy. It must never write to a replacement device to verify it.
        if request["action"] == "set":
            problem = str(exc)
        elif (wake.helper.read_journal(request["port"])
              or any(record.nodes[0].port == request["port"] for record in wake.helper.records())):
            problem = "The saved policy could not be confirmed removed. Refresh before retrying."
    return {"message": problem or "USB wake settings checked. Physical controller wake still needs a separate test.",
            "verified": not bool(problem), "device": observed, "plan": reviewed["plan"]}


def _require_display():
    api._require_graphical()
    if not api._display_available():
        raise RequestError("display_unavailable", "Display controls need Plasma Wayland and kscreen-doctor.")


def _display_modes():
    _require_display()
    return {"outputs": [{"name": name, "current": current, "current_timing": modes[current],
                         "modes": [{"id": identity, "timing": timing} for identity, timing in modes.items()]}
                        for name, (current, modes) in display.snapshot().items()]}


def _display_plan(parameters):
    _require_display()
    output = _text(parameters["output"], "display output", 80)
    temporary = _text(parameters["temporary"], "temporary timing", 80)
    expected = _text(parameters.get("expected", ""), "expected timing", 80, empty=True)
    if not re.fullmatch(config.FIELDS["KSCREEN_OUTPUT"], output):
        raise RequestError("invalid_request", "Choose a listed display output.")
    screens = display.snapshot()
    if output not in screens:
        raise RequestError("review_changed", "The selected display is no longer active. Refresh display modes.")
    current, modes = screens[output]
    target = display._mode_id(modes, temporary)
    if expected and display._mode_id(modes, expected) != current:
        raise RequestError("review_changed", "The current display mode changed. Refresh display modes.")
    if modes[target] == modes[current]:
        raise RequestError("invalid_request", "Choose a temporary timing different from the active timing.")
    plan = {"output": output, "temporary": temporary, "expected": expected,
            "current_timing": modes[current], "temporary_timing": modes[target], "screens": screens}
    return {"review": _fingerprint("display", plan), "output": output,
            "temporary": modes[target], "expected": modes[current],
            "summary": f"{output}: {modes[current]} → {modes[target]} for 2 seconds → {modes[current]}.\n{config.WARNING}"}


def _settings():
    values, revision = config.snapshot()
    labels = {
        "RESUME_DELAY": ("Resume delay (seconds)", "After resume", "integer"),
        "OPEN_STEAM_BIG_PICTURE": ("Open Steam Big Picture", "Steam", "boolean"),
        "STEAM_CLIENT": ("Steam installation", "Steam", "select"),
        "START_STEAM": ("Start Steam if closed", "Steam", "boolean"),
        "WAKE_DISPLAY": ("Request screen power on", "Display", "boolean"),
        "REFRESH_DISPLAY_DPMS": ("Refresh screen power for two seconds", "Display", "boolean"),
        "REFRESH_DISPLAY_MODE": ("Cycle display resolution (HDMI risk)", "Display", "boolean"),
        "KSCREEN_OUTPUT": ("Display output", "Display mode", "text"),
        "KSCREEN_TEMP_MODE": ("Temporary timing", "Display mode", "text"),
        "KSCREEN_RETURN_MODE": ("Expected current timing", "Display mode", "text"),
    }
    fields = []
    for key in config.FIELDS:
        label, group, kind = labels[key]
        field = {"key": key, "label": label, "group": group, "type": kind}
        if kind == "boolean":
            field["options"] = [{"value": "0", "label": "Off"}, {"value": "1", "label": "On"}]
        elif key == "STEAM_CLIENT":
            field["options"] = [{"value": value, "label": value.title()} for value in ("auto", "native", "flatpak")]
        elif kind == "integer":
            field.update(minimum=0, maximum=60)
        fields.append(field)
    return {"settings": values, "settings_revision": revision, "revision": revision,
            "fields": fields, "hdmi_warning": config.WARNING}


def _validate_changes(changes):
    if (not isinstance(changes, dict) or not changes or set(changes) - set(config.FIELDS)
            or any(not isinstance(value, str) for value in changes.values())):
        raise RequestError("invalid_request", "Choose supported settings with string values.")


def _check_display_settings(values, parameters):
    if "accept_hdmi_risk" in parameters:
        _boolean(parameters, "accept_hdmi_risk")
    if values["REFRESH_DISPLAY_MODE"] != "1":
        return
    if parameters.get("accept_hdmi_risk") is not True:
        raise RequestError("confirmation_required", config.WARNING + " Explicitly accept this risk before continuing.")
    options = {"output": values["KSCREEN_OUTPUT"], "temporary": values["KSCREEN_TEMP_MODE"],
               "expected": values["KSCREEN_RETURN_MODE"]}
    reviewed = _display_plan(options)
    _review(reviewed["review"], parameters.get("display_review"))
    # Preview through the existing display lock and validator as native Save
    # does. This does not perform a modeset.
    display.cycle(options["output"], options["temporary"], expected=reviewed["expected"])


def _settings_save(parameters):
    _keys(parameters, ("changes", "revision"), ("accept_hdmi_risk", "display_review"))
    _validate_changes(parameters["changes"])
    _revision(parameters["revision"])
    with config.transaction():
        values, revision = config.snapshot()
        if revision != parameters["revision"]:
            raise config.SettingsConflict("Settings changed in another window. Reload settings and try again.")
        values.update(parameters["changes"])
        config.validate(values)
        _check_display_settings(values, parameters)
        config.save(parameters["changes"], accept_risk=parameters.get("accept_hdmi_risk", False),
                    expected_revision=revision)
        return {**_settings(), "message": "Settings saved. They take effect on the next resume."}


def _selected_features(value=None):
    value = list(dependencies.features()) if value is None else value
    if (not isinstance(value, list) or not value or len(value) > len(_FEATURES)
            or any(not isinstance(item, str) or item not in _FEATURES for item in value)
            or len(set(value)) != len(value)):
        raise RequestError("invalid_request", "Choose supported prerequisite groups.")
    return sorted(value)


def _dependency_plan(features):
    report = dependencies.check(features)
    # Do not return a shell command for the client to execute or modify.
    result = {key: report[key] for key in ("ready", "can_install", "packages", "summary")}
    return {**result, "features": features, "review": _fingerprint("dependencies", {"features": features, **result})}


def _adapter_name(value):
    if not isinstance(value, str) or not _ADAPTER.fullmatch(value):
        raise RequestError("invalid_request", "Choose a detected Bluetooth adapter.")
    return value


def _bluetooth_devices(adapter=None):
    if adapter is not None:
        _adapter_name(adapter)
    paths = [path for path in bluetooth._paths() if re.fullmatch(r"/org/bluez/hci[0-9]+", path)]
    if adapter and "/org/bluez/" + adapter not in paths:
        raise RequestError("device_changed", "The selected Bluetooth adapter is no longer available.")
    try:
        default = bluetooth._adapter()
    except RuntimeError:
        default = None
    adapters, devices = [], []
    for path in paths:
        name = path.rsplit("/", 1)[-1]
        props = bluetooth._properties(path, bluetooth.ADAPTER, "Address", "Alias", "Powered", "Discovering")
        adapters.append({"adapter": name, "address": props["Address"],
                         "name": "".join(c for c in props["Alias"] if c.isprintable()),
                         "powered": props["Powered"], "discovering": props["Discovering"],
                         "is_default": path == default, **bluetooth._usb_adapter(name)})
        if adapter and name != adapter:
            continue
        for _path, device in bluetooth._devices(path):
            devices.append({**device, "adapter": name,
                            "target": {"kind": "bluetooth", "adapter": name, "address": device["address"]}})
    return {"adapters": adapters, "devices": devices,
            "default_adapter": default.rsplit("/", 1)[-1] if default else None}


def _discovery_adapter(adapter=None):
    default = bluetooth._adapter()
    if adapter is not None and default != "/org/bluez/" + _adapter_name(adapter):
        raise RequestError("adapter_changed", "Bluetooth discovery uses the desktop's default radio. Select this adapter in desktop Bluetooth settings, then refresh before scanning or pairing.")
    return default


def _bluetooth_power_on(parameters):
    _keys(parameters, ("adapter", "address", "confirm"))
    _confirm(parameters)
    api._require_graphical()
    name = _adapter_name(parameters["adapter"])
    address = _text(parameters["address"], "Radio address", 17)
    if not re.fullmatch(bluetooth.ADDRESS, address):
        raise RequestError("invalid_request", "Choose a detected Bluetooth radio.")
    path = "/org/bluez/" + name

    def powered():
        props = bluetooth._properties(path, bluetooth.ADAPTER, "Address", "Powered")
        if props["Address"] != address:
            raise RequestError("adapter_changed", "The selected radio changed. Refresh Bluetooth and choose it again.")
        return props["Powered"] is True

    if not powered():
        bluetooth._run(*bluetooth.BUS, "--timeout=5s", "set-property", "org.bluez", path,
                       bluetooth.ADAPTER, "Powered", "b", "true")
        # A radio can still be starting after BlueZ accepts the change.
        # Recheck its identity on every read without repeating the write.
        for _ in range(10):
            if powered():
                break
            time.sleep(0.2)
        else:
            raise RuntimeError("Bluetooth is still off. Check airplane mode and your desktop Bluetooth settings.")
    return {"adapter": name, "powered": True, "message": "Bluetooth is on. You can now check for controllers."}


def _bluetooth_scan(parameters):
    _keys(parameters, (), ("adapter", "seconds"))
    api._require_graphical()
    seconds = parameters.get("seconds", 10)
    if type(seconds) is not int or not 1 <= seconds <= 60:
        raise RequestError("invalid_request", "Scan for 1 through 60 seconds.")
    path = _discovery_adapter(parameters.get("adapter"))
    with bluetooth._discovery(path, seconds):
        time.sleep(seconds)
        # A default-radio change cannot return a different adapter's results.
        _discovery_adapter(path.rsplit("/", 1)[-1])
        return _bluetooth_devices(path.rsplit("/", 1)[-1])


def _bluetooth_connect(parameters):
    _keys(parameters, ("adapter", "address", "pair", "trust", "confirm"))
    _confirm(parameters)
    api._require_graphical()
    adapter = _adapter_name(parameters["adapter"])
    address = _text(parameters["address"], "Bluetooth address", 17)
    if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address):
        raise RequestError("invalid_request", "Use the exact uppercase Bluetooth address from discovery.")
    pair, trust = _boolean(parameters, "pair"), _boolean(parameters, "trust")
    path = "/org/bluez/" + adapter
    target = bluetooth._find(path, address)
    if target and target[1]["paired"] and target[1]["connected"]:
        device_path, state = target
    else:
        _discovery_adapter(adapter)
        with bluetooth._discovery(path, 100):
            time.sleep(2)
            deadline = time.monotonic() + 6
            while True:
                target = bluetooth._find(path, address)
                if target:
                    device_path, state = target
                    break
                if time.monotonic() >= deadline:
                    raise RequestError("device_changed", "This address is no longer listed on the selected radio. Scan again.")
                time.sleep(0.6)
            if not state["paired"]:
                if not pair:
                    raise RequestError("pairing_required", "Choose Pair and connect for this unpaired device.")
                state = bluetooth._apply(device_path, "Pair", "paired", 55)
            if not state["connected"]:
                state = bluetooth._apply(device_path, "Connect", "connected", 20)
    if trust and not state["trusted"]:
        state = bluetooth._apply(device_path, "Trust", "trusted", 5)
    observed = bluetooth._find(path, address)
    if not observed or not observed[1]["paired"] or not observed[1]["connected"]:
        raise RuntimeError("Bluetooth connection did not persist. Refresh the selected adapter before retrying.")
    if trust and not observed[1]["trusted"]:
        raise RuntimeError("Bluetooth trust was not confirmed. Refresh the selected device before retrying.")
    return {"device": {**observed[1], "adapter": adapter,
                       "target": {"kind": "bluetooth", "adapter": adapter, "address": address}},
            "message": "Bluetooth connection verified. Test controller input separately."}


def _bluetooth_wake(parameters):
    _keys(parameters, ("target", "enabled", "confirm"))
    _confirm(parameters)
    api._require_graphical()
    enabled = _boolean(parameters, "enabled")
    binding = _binding(parameters["target"])
    if binding["kind"] != "bluetooth":
        raise RequestError("invalid_request", "Choose a controller paired directly with this PC over Bluetooth.")
    # Resolve the object on the selected radio, regardless of the desktop
    # default. Never accept a BlueZ object path from the browser.
    adapter = "/org/bluez/" + _adapter_name(binding["adapter"])
    match = bluetooth._find(adapter, binding["address"])
    if not match:
        raise RequestError("device_changed", "The selected controller is no longer on this Bluetooth adapter. Refresh devices.")
    path = match[0]

    def observe():
        if not bluetooth._is_controller(path):
            raise RequestError("device_changed", "Select a Bluetooth device that Linux recognizes as a game controller.")
        allowed = bluetooth._wake_allowed(path)
        # Cached objects can remain present after a controller disconnects.
        # Recheck identity and pairing after the optional property queries.
        live = bluetooth._device(path)
        if live["address"] != binding["address"] or not live["paired"] or not live["connected"]:
            raise RequestError("device_changed", "Pair and connect this controller on the selected Bluetooth adapter, then refresh devices.")
        return allowed

    current = observe()
    if current is None:
        raise RequestError("wake_unavailable", "BlueZ did not report a wake permission for this controller. You can continue setup without changing it.")
    if current != enabled:
        bluetooth._set_wake_allowed(path, enabled)
        if observe() is not enabled:
            raise RuntimeError("Could not verify the Bluetooth wake permission. Refresh devices and check the controller again.")
    state = "on" if enabled else "off"
    return {"target": binding, "wake_allowed": enabled, "verified": True,
            "message": f"Bluetooth wake permission is {state} for this controller. Test PC wake separately."}


def _shortcut_key(parameters):
    key = parameters.get("key", shortcut.DEFAULT_KEY)
    if not isinstance(key, str) or key not in shortcut.KEYS:
        raise RequestError("invalid_request", "Choose Ctrl+Alt+Shift and one uppercase letter A–Z.")
    return key


def _invalidate_trial(parameters, checks):
    if "target" in parameters:
        target = _resolve_target(parameters["target"])
        verification.record_many(target, dict.fromkeys(checks, "skip"))


def _idle_trial(binding, profile_id, *, adapter):
    """Recheck the reviewed idle receiver without ever rebinding to it."""
    if adapter:
        active_id, idle_id, idle_name = "2dc8:3106", "2dc8:3107", "idle"
    else:
        active_id, idle_id, idle_name = "2dc8:310b", "2dc8:3109", "8bitdo pro 3 receiver"
    if binding["kind"] != "usb" or binding["id"] != active_id:
        raise RequestError("invalid_request", "Choose the saved active receiver for this sleep test.")
    idle = dict(binding, id=idle_id)
    profiles = controller_profiles.load()
    profile = controller_profiles.find_by_binding(profiles, binding)
    if (not profile or profile["id"] != profile_id
            or (adapter and profile.get("connection_type") not in ("adapter", "adapter2"))
            or (not adapter and (profile["model_id"] != "pro-3"
                                 or profile.get("connection_type", "auto") not in ("auto", "receiver")))
            or controller_profiles.find_by_binding(profiles, idle)):
        raise RequestError("device_changed", "Check the saved receiver connection again before testing sleep.")
    receiver = _usb_device(idle)
    if (receiver["port"] != binding["port"] or receiver["kind"] != "receiver"
            or receiver["name"].casefold() != idle_name or receiver["gamepads"] != []):
        raise RequestError("device_changed", "Check the idle receiver and review the sleep test again.")
    # Only invalidate the saved controller's observations. An idle receiver
    # has a different verification.identity and cannot prove any test passed.
    return {**binding, "key": binding["port"], "kind": "controller", "adapter": ""}


def _verification_history(target):
    selected = _resolve_target(target)
    return {"checks": list(verification.CHECKS), "history": verification.history(selected),
            "latest": verification.latest(selected)}


def dispatch(request):
    """Dispatch a validated envelope with its transport operation ID removed."""
    action, parameters = request["action"], request["parameters"]
    if action == "operation_list":
        _keys(parameters, (), ("limit", "cursor"))
        return operations.browser_list(limit=parameters.get("limit", 100), cursor=parameters.get("cursor"))
    if action == "operation_ack":
        _keys(parameters, ("id", "confirm"))
        _confirm(parameters)
        return operations.browser_ack(parameters["id"])
    if action in api.ACTIONS and action != "refresh_display":
        return api.dispatch(request)
    if action == "refresh_display":
        _keys(parameters, ("confirm",), ("target",))
        _confirm(parameters)
        _require_display()
        _invalidate_trial(parameters, ("trigger", "picture", "audio"))
        return api.dispatch({**request, "parameters": {"confirm": True}})
    if action == "catalog":
        _keys(parameters, (), ("query", "verified"))
        if "verified" in parameters and type(parameters["verified"]) is not bool:
            raise RequestError("invalid_request", "Choose verified or unverified models, or omit the filter.")
        return _catalog(_text(parameters.get("query", ""), "catalog query", 100, empty=True),
                        parameters.get("verified"))
    if action == "quiver_layout":
        _keys(parameters, ("project",), ("connection", "inputs"))
        if "inputs" in parameters and not isinstance(parameters["inputs"], list):
            raise RequestError("invalid_request", "Provide a list of recorded controls.")
        try:
            return quiver.layout(parameters["project"], parameters.get("inputs"),
                                 connection=parameters.get("connection", "xinput"))
        except ValueError as exc:
            raise RequestError("invalid_request", str(exc)) from None
    if action == "profiles":
        _keys(parameters, ())
        return _profiles()
    if action == "firmware_check":
        _keys(parameters, ("id", "revision"))
        profile_id, revision = _identifier(parameters["id"]), _revision(parameters["revision"])
        profiles = controller_profiles._current(revision)
        profile = profiles[controller_profiles._index(profiles, profile_id)]
        result = firmware.check(profile["binding"])
        controller_profiles._current(revision)
        return result
    if action == "profile_save":
        return _profile_save(parameters)
    if action in {"profile_delete", "profile_steam_player"}:
        required = ("id", "revision", "confirm") + (("player",) if action == "profile_steam_player" else ())
        _keys(parameters, required)
        _confirm(parameters)
        profile_id, revision = _identifier(parameters["id"]), _revision(parameters["revision"])
        if action == "profile_delete":
            revision = controller_profiles.delete(profile_id, expected_revision=revision)
            return {"revision": revision, "message": "Controller label removed. Device setup remains available."}
        profile, revision = controller_profiles.confirm_steam_player(profile_id, parameters["player"], expected_revision=revision)
        return {"profile": profile, "revision": revision, "message": "Saved your manual Steam player observation."}
    if action == "devices":
        _keys(parameters, (), ("all",))
        return _devices(_boolean(parameters, "all") if "all" in parameters else False)
    if action in {"pro3_check", "pro3_apply", "pro3_test"}:
        return _pro3(action, parameters)
    if action in {"plex_check", "plex_apply"}:
        return _plex(action, parameters)
    if action in {"console_check", "console_apply"}:
        return _console(action, parameters)
    if action in {"setup_check", "setup_apply"}:
        _keys(parameters, ("target",) if action == "setup_check" else ("target", "review", "confirm"))
        if action == "setup_apply":
            _confirm(parameters)
            api._require_graphical()
        plan, result = _setup_plan(parameters["target"])
        if action == "setup_apply":
            _review(result["review"], parameters["review"])
            quicksetup.apply(plan)
            _plan, result = _setup_plan(parameters["target"])
        return result
    if action in ("wake_preview", "wake_apply") and "shared_hub" in parameters:
        return _shared_wake(parameters, apply=action == "wake_apply")
    if action == "wake_preview":
        _keys(parameters, ("target", "state", "persistent", "parents"), ("undo", "receiver_only"))
        return _wake_plan(parameters)[3]
    if action == "wake_apply":
        return _wake_apply(parameters)
    if action == "settings_get":
        _keys(parameters, ())
        return _settings()
    if action == "settings_save":
        return _settings_save(parameters)
    if action == "display_modes":
        _keys(parameters, ())
        return _display_modes()
    if action == "display_diagnose":
        _keys(parameters, ())
        return display.diagnose()
    if action in {"display_cycle_preview", "display_cycle"}:
        required = ("output", "temporary") + (("review", "confirm", "accept_hdmi_risk") if action == "display_cycle" else ())
        _keys(parameters, required, ("expected", "target") if action == "display_cycle" else ("expected",))
        if action == "display_cycle":
            _confirm(parameters)
            if not _boolean(parameters, "accept_hdmi_risk"):
                raise RequestError("confirmation_required", config.WARNING)
        result = _display_plan(parameters)
        if action == "display_cycle":
            _review(result["review"], parameters["review"])
            _invalidate_trial(parameters, ("trigger", "picture", "audio"))
            display.cycle(result["output"], result["temporary"], apply=True, expected=result["expected"])
            return {"message": "Temporary display mode completed and restoration checked.", **_display_modes()}
        return result
    if action == "bluetooth_devices":
        _keys(parameters, (), ("adapter",))
        return _bluetooth_devices(parameters.get("adapter"))
    if action == "bluetooth_power_on":
        return _bluetooth_power_on(parameters)
    if action == "bluetooth_scan":
        return _bluetooth_scan(parameters)
    if action == "bluetooth_connect":
        return _bluetooth_connect(parameters)
    if action == "bluetooth_wake":
        return _bluetooth_wake(parameters)
    if action in {"dependencies_check", "dependencies_install"}:
        _keys(parameters, () if action == "dependencies_check" else ("features", "review", "confirm"),
              ("features",) if action == "dependencies_check" else ())
        if action == "dependencies_install":
            _confirm(parameters)
            api._require_graphical()
        features = _selected_features(parameters.get("features"))
        result = _dependency_plan(features)
        if action == "dependencies_install":
            _review(result["review"], parameters["review"])
            if not result["ready"]:
                if not result["can_install"] or not result["packages"]:
                    raise RequestError("installation_unavailable", "Automatic installation is unavailable. Review the prerequisite report.")
                dependencies.install(features, result["packages"])
                result = _dependency_plan(features)
        return result
    if action == "shortcut_prepare":
        _keys(parameters, ("confirm",), ("key", "target", "community_layout"))
        _confirm(parameters)
        api._require_graphical()
        key = _shortcut_key(parameters)
        community = _boolean(parameters, "community_layout") if "community_layout" in parameters else False
        if community and key != shortcut.DEFAULT_KEY:
            raise RequestError("invalid_request", f"The PudgyPad community layout requires {shortcut.DEFAULT_KEY}.")
        _invalidate_trial(parameters, ("input",))
        return shortcut.prepare(key, community_layout=community)
    if action in {"shortcut_inspect", "shortcut_install", "shortcut_remove"}:
        _keys(parameters, () if action == "shortcut_inspect" else ("confirm",),
              ("key",) if action != "shortcut_remove" else ())
        if action == "shortcut_inspect":
            return {**shortcut.inspect(_shortcut_key(parameters)), "keys": list(shortcut.KEYS)}
        _confirm(parameters)
        api._require_graphical()
        return shortcut.remove() if action == "shortcut_remove" else shortcut.install(_shortcut_key(parameters))
    if action in {"steam_launch", "steam_controller_settings"}:
        _keys(parameters, (), ("target",))
        api._require_graphical()
        _invalidate_trial(parameters, ("input",))
        if action == "steam_controller_settings":
            return {"message": shortcut.open_steam()}
        steam.launch_now()
        return {"message": "Steam Big Picture requested. Test your selected controller's input in Steam."}
    if action == "suspend":
        idle_key = "idle_adapter_profile" if "idle_adapter_profile" in parameters else "idle_pro3_profile"
        _keys(parameters, ("confirm",), ("target", idle_key))
        _confirm(parameters)
        api._require_graphical()
        checks = ("wake", "picture", "audio")
        if idle_key in parameters:
            binding = _binding(parameters.get("target"))
            profile_id = _identifier(parameters[idle_key])
            adapter = idle_key == "idle_adapter_profile"
            target = _idle_trial(binding, profile_id, adapter=adapter)
            verification.record_many(target, dict.fromkeys(checks, "skip"))
            # Capturing context can take seconds. Stop if the pad woke or
            # the saved connection changed while recording the trial.
            api._require_graphical()
            _idle_trial(binding, profile_id, adapter=adapter)
        else:
            _invalidate_trial(parameters, checks)
        subprocess.run(["systemctl", "suspend"], check=True, timeout=30, stdin=subprocess.DEVNULL)
        return {"message": "Suspend requested. Record wake, picture and audio separately after returning."}
    if action == "resume_test":
        _keys(parameters, ("confirm", "revision"), ("target", "accept_hdmi_risk", "display_review"))
        _confirm(parameters)
        api._require_graphical()
        _revision(parameters["revision"])
        values, revision = config.snapshot()
        if revision != parameters["revision"]:
            raise config.SettingsConflict("Saved resume actions changed. Reload settings and review the test again.")
        _check_display_settings(values, parameters)
        _invalidate_trial(parameters, ("picture", "audio"))
        session.resume(settings=values)
        return {"message": "Reviewed resume actions requested. Saved preferences are unchanged."}
    if action == "verification_history":
        _keys(parameters, ("target",))
        return _verification_history(parameters["target"])
    if action == "verification_record":
        _keys(parameters, ("target", "answers"))
        answers = parameters["answers"]
        if (not isinstance(answers, dict) or not answers or set(answers) - set(verification.CHECKS)
                or any(value not in ("yes", "no", "skip") for value in answers.values())):
            raise RequestError("invalid_request", "Answer supported checks with yes, no or skip.")
        selected = _resolve_target(parameters["target"])
        items = verification.record_many(selected, answers)
        return {"observations": items, "latest": verification.latest(selected), "message": "Your observations were saved."}
    if action == "support_report":
        _keys(parameters, ("target",))
        return {"report": verification.support_report(_resolve_target(parameters["target"]))}
    if action == "wake_research":
        _keys(parameters, ())
        return wake_research.guide()
    if action == "system_checks":
        _keys(parameters, ())
        report = doctor.report(include_decky=False)
        return {"report": report, "repairs": [{"label": label, "page": page} for label, page in doctor.repairs(report)]}
    if action == "decky_check":
        _keys(parameters, ())
        report = decky.report()
        return {"report": report, "summary": decky.describe(report)}
    if action == "power_on":
        _keys(parameters, ())
        result = power_on.report()
        return {**result, "guidance": power_on.describe(result)}
    if action == "recovery_status":
        _keys(parameters, ())
        return {"summary": startup.status()}
    raise RequestError("invalid_request", "Unknown browser action.")


def _respond(request):
    try:
        with redirect_stdout(sys.stderr):
            result = dispatch(request)
        return {"api_version": API_VERSION, "ok": True, "result": _json(result)}
    except (RequestError, operations.OperationError) as exc:
        return _error(exc.code, exc)
    except config.SettingsConflict as exc:
        return _error("settings_conflict", exc)
    except _ERRORS as exc:
        return _error("action_failed", exc)


def respond(request):
    """Validate the local boundary and persist every browser mutation receipt."""
    try:
        _normal_user()
        if not isinstance(request, dict) or set(request) != {"api_version", "action", "parameters"}:
            raise RequestError("invalid_request", "Provide api_version, action and parameters.")
        if type(request["api_version"]) is not int or request["api_version"] != API_VERSION:
            raise RequestError("unsupported_api", "Update the browser app and local service to compatible versions.")
        action, parameters = request["action"], request["parameters"]
        if not isinstance(action, str) or action not in ACTIONS or not isinstance(parameters, dict):
            raise RequestError("invalid_request", "Unknown action or invalid parameters.")
        try:
            raw = json.dumps(request, ensure_ascii=True, allow_nan=False)
            if len(raw.encode()) > MAX_REQUEST:
                raise ValueError
        except (TypeError, ValueError, RecursionError):
            raise RequestError("invalid_request", "Provide one JSON request of at most 16 KiB.") from None
        if action in READ_ACTIONS | BOOKKEEPING_ACTIONS:
            if "operation_id" in parameters:
                raise RequestError("invalid_request", "Read and acknowledgement actions do not accept their own operation IDs.")
            return _respond(request)
        if "operation_id" not in parameters:
            raise RequestError("operation_id_required", "Create a new operation UUID before requesting a change.")
        clean = {**request, "parameters": {key: value for key, value in parameters.items() if key != "operation_id"}}
        record = operations.execute(parameters["operation_id"], clean, lambda: _respond(clean))
        metadata = {"id": record["operation_id"], "state": record["state"]}
        if record["state"] == "completed":
            return {**record["result"], "operation": metadata}
        error = record.get("error", {"code": "operation_running", "message": "This operation is still running. Query its status instead of repeating it."})
        return {"api_version": API_VERSION, "ok": False, "error": error, "operation": metadata}
    except (RequestError, operations.OperationError) as exc:
        return _error(exc.code, exc)


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def _constant(_value):
    raise ValueError("Non-finite JSON value.")


def main(args=None):
    """Read exactly one bounded JSON document and write exactly one envelope."""
    try:
        raw = sys.stdin.read(MAX_REQUEST + 1)
        if len(raw.encode("utf-8")) > MAX_REQUEST:
            raise ValueError("Request too large.")
        request = json.loads(raw, object_pairs_hook=_unique_keys, parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError):
        reply = _error("invalid_request", "Provide one JSON request of at most 16 KiB without duplicate fields.")
    else:
        reply = respond(request)
    print(json.dumps(reply, ensure_ascii=True, allow_nan=False))
    return 0 if reply["ok"] else 1
