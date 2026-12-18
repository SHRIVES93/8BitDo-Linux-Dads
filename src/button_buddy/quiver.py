"""Read Quiver metadata and build one opt-in SDL2 launch flag. Never edit a library."""
import json
import os
from pathlib import Path
import re
import stat
import struct

from . import usb


# The same physical N64 buttons need different outputs in each project's
# default controls. Use digital C alternatives so the camera can't consume them.
PROJECTS = {
    "zelda64": ("thelegendofzeldamajorasmaskandocarinaoftime-zelda64recompiled", "1.2.2",
                ("a", "x", "lefttrigger", "leftshoulder", "righttrigger", "start",
                 "rightstick", "rightshoulder", "y", "b")),
    "banjo": ("banjokazooie-banjorecompiled", "1.0.2",
              ("a", "x", "lefttrigger", "rightstick", "righttrigger", "start",
               "rightshoulder", "leftshoulder", "y", "b")),
}
BUTTONS = ("A", "B", "Z", "L", "R", "Start", "C up", "C down", "C left", "C right")
OUTPUTS = {"a": "A", "x": "X", "lefttrigger": "LT", "leftshoulder": "LB", "righttrigger": "RT",
           "start": "Start", "rightstick": "Right stick click", "rightshoulder": "RB", "y": "Y", "b": "B"}
# Standard browser buttons -> SDL2 raw Linux xpad inputs. Treat the adapter's
# triggers as digital and split each right-stick axis into two independent keys.
SOURCES = {0: "b0", 1: "b1", 2: "b2", 3: "b3", 4: "b4", 5: "b5",
           6: "+a2", 7: "+a5", 8: "b6", 9: "b7", 10: "b9", 11: "b10",
           16: "-a3", 17: "+a3", 18: "-a4", 19: "+a4"}


def _read_json(path, limit=4 * 1024 * 1024):
    # Files and option strings are owned by other apps. Bound reads and
    # never copy through a path, executable or launch argument from a manifest.
    with open(path, "rb", opener=_open_readonly) as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError
    return json.loads(data)


def _open_readonly(path, flags):
    return os.open(path, flags | os.O_NONBLOCK | os.O_NOFOLLOW)


def _quiver_install(slug):
    data_home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    root = data_home / "com.quiverlauncher.app"
    library = _read_json(root / "library.json")
    installs = _read_json(root / "installs.json")
    if not isinstance(library, list) or not isinstance(installs, dict):
        raise ValueError
    matches = [installs[item["id"]] for item in library
               if isinstance(item, dict) and item.get("slug") == slug and not item.get("removed")
               and isinstance(item.get("id"), str) and item["id"] in installs]
    if len(matches) != 1 or not isinstance(matches[0], dict):
        return None
    return matches[0]


def _receiver_guid():
    pads = [d for d in usb.discover() if d["id"] == "045e:028e" and d["gamepads"]]
    if len(pads) != 1:
        return None
    pad = pads[0]
    if ("8bitdo" not in pad["name"].lower() or "xpad" not in pad["drivers"]
            or len(pad["gamepads"]) != 1):
        return None
    device = usb.INPUT / Path(pad["gamepads"][0]).name / "device"
    # xpad's exact button and axis order matters. Extra controls shift SDL indices.
    modalias = usb._read(device / "modalias")
    match = re.fullmatch(r"input:b0003v045Ep028Ee([0-9a-fA-F]{4})-e[0-9A-F,]+"
                         r"k130,131,133,134,136,137,13A,13B,13C,13D,13E,ra0,1,2,3,4,5,10,11,m.*", modalias)
    if not match or usb._read(device / "name") != "Microsoft X-Box 360 pad":
        return None
    # SDL2 Linux uses CRC16 of this input name, not the USB product string.
    return struct.pack("<8H", 3, 0xb881, 0x045e, 0, 0x028e, 0, int(match[1], 16), 0).hex()


def _zelda_settings():
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "Zelda64Recompiled"
    try:
        camera = _read_json(config / "general.json", 65536)
        enabled = isinstance(camera, dict) and camera.get("analog_cam_mode") == "On"
    except FileNotFoundError:
        enabled = False
    try:
        data = _read_json(config / "controls.json", 65536)
    except FileNotFoundError:
        return enabled, True
    controls = data.get("controller") if isinstance(data, dict) else None
    # Digital buttons use SDL indices, analog inputs are signed one-based axes.
    expected = {"A": (3, 0), "B": (3, 2), "Z": (4, 5), "L": (3, 9), "R": (4, 6),
                "START": (3, 6), "C_UP": (3, 8), "C_DOWN": (3, 10), "C_LEFT": (3, 3), "C_RIGHT": (3, 1)}
    compatible = isinstance(controls, dict) and all(
        isinstance(controls.get(name), list) and any(
            isinstance(value, dict) and (value.get("input_type"), value.get("input_id")) == binding
            for value in controls[name]) for name, binding in expected.items())
    return enabled, compatible


def _flag(guid, project, outputs, inputs):
    fields = [guid, "PudgyPad-N64-" + project]
    fields.extend(output + ":" + SOURCES[source] for output, source in zip(outputs, inputs))
    if 8 not in inputs:
        fields.append("back:b6")
    fields.extend(("guide:b8", "leftx:a0", "lefty:a1", "dpup:h0.1", "dpright:h0.2",
                   "dpdown:h0.4", "dpleft:h0.8", "platform:Linux"))
    return "SDL_GAMECONTROLLERCONFIG=" + ",".join(fields) + ","


def layout(project, inputs=None):
    """Return manual targets even when we cannot build a launch flag."""
    if not isinstance(project, str) or project not in PROJECTS:
        raise ValueError("Choose a supported Quiver project.")
    if inputs is not None and (not isinstance(inputs, list) or len(inputs) != len(BUTTONS)
                               or any(type(i) is not int or i not in SOURCES for i in inputs)
                               or len(set(inputs)) != len(inputs)):
        raise ValueError("Record ten distinct XInput controls.")
    slug, version, outputs = PROJECTS[project]
    result = {"ready": False, "existing": False, "camera": False, "options": "",
              "steps": [{"button": key, "output": OUTPUTS[value]} for key, value in zip(BUTTONS, outputs)]}

    def unavailable(message):
        return {**result, "message": message}

    try:
        install = _quiver_install(slug)
    except (OSError, ValueError, RecursionError):
        return unavailable("Couldn’t read the Quiver library. Open Quiver on this desktop and check again.")
    if install is None:
        return unavailable("Couldn’t identify one installation of this project in Quiver.")
    if install.get("version") not in (version, "v" + version) or install.get("wine"):
        return unavailable(f"This profile expects the Linux release {version}. Check the game’s controls first.")
    launch = install.get("launch", {})
    if not isinstance(launch, dict) or launch.get("executable"):
        return unavailable("Check your custom executable and its controller settings in Quiver.")
    flags = launch.get("command", "")
    if not isinstance(flags, str) or "SDL_GAMECONTROLLERCONFIG" in flags:
        return unavailable("Review the existing launch flags in Quiver before adding an SDL mapping.")
    result["existing"] = bool(flags.strip())
    if project == "zelda64":
        try:
            result["camera"], compatible = _zelda_settings()
        except (OSError, ValueError, RecursionError):
            return unavailable("Couldn’t check Zelda’s saved settings. Review the in-game controls first.")
        if not compatible:
            return unavailable("Zelda’s saved controls differ. Keep your bindings and map to those outputs in Steam.")
    try:
        guid = _receiver_guid()
    except (OSError, RuntimeError):
        guid = None
    if not guid:
        return unavailable("Connect one 8BitDo receiver in XInput mode (045e:028e, Linux xpad). "
                           "Disconnect other Xbox 360 pads and check again.")
    if inputs is not None:
        result["options"] = _flag(guid, project, outputs, inputs)
    return {**result, "ready": True,
            "message": f"Found release {version} and an 8BitDo XInput receiver. Use the game’s default controls."}
