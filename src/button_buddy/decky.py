"""Read-only, optional Decky installation checks; never claim Steam UI readiness."""
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess


DECKY_GUIDE_URL = "https://github.com/SteamDeckHomebrew/decky-loader#installation"
PLUGIN_GUIDE_URL = "https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/decky.md"
UNIT = "plugin_loader.service"
MAX_METADATA = 65536
MAX_PLUGINS = 256
PROPERTIES = ("LoadState", "ActiveState", "SubState", "Environment", "WorkingDirectory", "ExecStart",
              "EnvironmentFiles", "UnsetEnvironment", "PassEnvironment", "RootDirectory", "RootImage")


def _unit(user=False):
    args = ("systemctl", *(("--user",) if user else ()), "--no-pager", "show", UNIT,
            "--property=" + ",".join(PROPERTIES))
    try:
        proc = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, errors="replace", timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    if len(proc.stdout) > MAX_METADATA:
        return None
    fields = dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)
    if fields.get("LoadState") == "not-found" and proc.returncode in (0, 1, 4):
        return {"LoadState": "not-found"}
    if proc.returncode or fields.get("LoadState") not in ("loaded", "masked", "bad-setting", "error"):
        return None
    return {key: fields.get(key, "") for key in PROPERTIES}


def _absolute(value):
    # systemd supports escapes and specifiers beyond shell quoting. Do not guess
    # an expanded path, or inspect the default instead of a custom installation.
    if (not isinstance(value, str) or not value or len(value) > 4096
            or any(character in value for character in "\\$%")
            or any(ord(character) < 32 for character in value)):
        return None
    path = Path(value)
    return path if path.is_absolute() else None


def _homebrew(unit):
    if any(unit.get(key) for key in ("EnvironmentFiles", "UnsetEnvironment", "PassEnvironment",
                                     "RootDirectory", "RootImage")):
        return None
    value = unit.get("Environment", "")
    if "\\" in value:
        return None
    try:
        assignments = shlex.split(value)
    except ValueError:
        return None
    environment = dict(item.split("=", 1) for item in assignments if "=" in item)
    # These are the loader's runtime settings. HOMEBREW_FOLDER is only an
    # installer substitution; DECKY_PLUGIN_DIR names one plugin, not this root.
    for key in ("PRIVILEGED_PATH", "UNPRIVILEGED_PATH", "PLUGIN_PATH"):
        if key in environment:
            path = _absolute(environment[key])
            return path.parent if path is not None and key == "PLUGIN_PATH" else path
    # Frozen Decky derives its root from the real executable, not WorkingDirectory.
    # Only recognize the standard binary layout; source/custom launchers are unknown.
    match = re.search(r"(?:^|[ {])path=([^;]+?)\s*;", unit.get("ExecStart", ""))
    executable = _absolute(match.group(1)) if match else None
    if executable is None or executable.name != "PluginLoader" or executable.parent.name != "services":
        return None
    try:
        executable = executable.resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    return executable.parent.parent if executable.parent.name == "services" else None


def _regular(path, executable=False):
    try:
        info = path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return None
    return (stat.S_ISREG(info.st_mode) and info.st_size > 0
            and (not executable or bool(info.st_mode & 0o111)))


def _metadata(path):
    """Read bounded JSON from a regular file, without blocking on a FIFO."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return "invalid", None
            data = stream.read(MAX_METADATA + 1)
    except (FileNotFoundError, NotADirectoryError):
        return "missing", None
    except OSError:
        return "unknown", None
    if len(data) > MAX_METADATA:
        return "invalid", None
    try:
        value = json.loads(data)
    except (ValueError, UnicodeError, RecursionError):
        return "invalid", None
    return ("ok", value) if isinstance(value, dict) else ("invalid", None)


def _version(value):
    # The current package format uses X.Y.Z. Never copy arbitrary metadata into
    # diagnostics, which users may share publicly.
    return value if isinstance(value, str) and re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", value) else None


def _plugin_directory(path):
    manifest_state, manifest = _metadata(path / "plugin.json")
    package_state, package = _metadata(path / "package.json")
    manifest = manifest or {}
    package = package or {}
    identified = (path.name == "ButtonBuddy" or manifest.get("name") == "Button Buddy"
                  or package.get("name") == "button-buddy-decky")
    if not identified:
        uncertain = any(state in ("unknown", "invalid") for state in (manifest_state, package_state))
        return None, None, uncertain
    if "unknown" in (manifest_state, package_state):
        return "unknown", None, True
    if (manifest_state != "ok" or package_state != "ok"
            or manifest.get("name") != "Button Buddy" or package.get("name") != "button-buddy-decky"):
        return "incomplete", None, False
    files = [_regular(path / filename) for filename in ("main.py", "dist/index.js")]
    if None in files:
        return "unknown", None, True
    if not all(files):
        return "incomplete", None, False
    return "installed", _version(package.get("version")), False


def _plugin(homebrew):
    if homebrew is None:
        return "unknown", None
    found = []
    uncertain = False
    try:
        with os.scandir(homebrew / "plugins") as entries:
            for index, entry in enumerate(entries):
                if index >= MAX_PLUGINS:
                    return "unknown", None
                if entry.is_symlink():
                    uncertain = True
                    continue
                try:
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                    state, version, unreadable = _plugin_directory(Path(entry.path))
                except OSError:
                    uncertain = True
                    continue
                uncertain |= unreadable
                if state is not None:
                    found.append((state, version))
    except (FileNotFoundError, NotADirectoryError):
        return "missing", None
    except OSError:
        return "unknown", None
    if len(found) > 1:
        return "unknown", None
    if found:
        return found[0]
    return ("unknown" if uncertain else "missing"), None


def _loader_state(unit):
    if unit.get("LoadState") in ("bad-setting", "error") or unit.get("ActiveState") == "failed":
        return "failed"
    if unit.get("LoadState") == "masked" or unit.get("ActiveState") == "inactive":
        return "inactive"
    if unit.get("ActiveState") == "active" and unit.get("SubState") in ("", "running"):
        return "running"
    return "unknown"


def report():
    """Return normalized local observations; missing Decky never blocks setup."""
    units = [_unit(), _unit(user=True)]
    configured = [unit for unit in units if unit is not None and unit["LoadState"] != "not-found"]
    running = [unit for unit in configured if _loader_state(unit) == "running"]
    selected = running if running else configured
    if len(selected) == 1:
        state = _loader_state(selected[0])
        # An active service is positive evidence even when the other manager is
        # inaccessible. With only a stopped unit, another running copy is unknown.
        if state != "running" and None in units:
            state = "unknown"
        plugin, version = _plugin(_homebrew(selected[0]))
    elif selected:
        state, plugin, version = "unknown", "unknown", None
    else:
        try:
            homebrew = Path.home() / "homebrew"
        except (OSError, RuntimeError):
            homebrew = None
        binary = _regular(homebrew / "services/PluginLoader", executable=True) if homebrew else None
        state = "unknown" if None in units or binary is None else "inactive" if binary else "missing"
        # Leftover plugin files survive Decky's non-wipe uninstall. They are
        # reported separately and never make the loader look installed.
        plugin, version = _plugin(homebrew if None not in units else None)
    return {"loader": state, "plugin": plugin, "plugin_version": version}


def describe(data):
    loader = {
        "running": "Decky Loader: service running. Confirm the Decky tab appears in Steam's Quick Access Menu.",
        "inactive": "Decky Loader: needs attention. Its service is stopped, disabled, masked or missing; follow Decky's recovery guidance.",
        "failed": "Decky Loader: needs attention. Its service failed or could not load; follow Decky's recovery guidance.",
        "missing": "Decky Loader: not detected. Install Decky to use Button Buddy inside Steam Big Picture.",
        "unknown": "Decky Loader: couldn't verify its state. Check Decky manually in Steam and follow the setup guide.",
    }
    plugin = {
        "installed": "Button Buddy plugin: installation files detected. Open it in Decky to verify that it loads and connects.",
        "missing": "Button Buddy plugin: not detected. Follow the plugin installation guide after setting up Decky.",
        "incomplete": "Button Buddy plugin: installation looks incomplete. Reinstall the packaged plugin ZIP using the guide.",
        "unknown": "Button Buddy plugin: couldn't verify its installation. Check it in Decky and follow the plugin guide.",
    }
    lines = ["Optional: Steam Big Picture / Decky",
             loader.get(data.get("loader"), loader["unknown"]),
             plugin.get(data.get("plugin"), plugin["unknown"])]
    version = _version(data.get("plugin_version"))
    if version and data.get("plugin") == "installed":
        lines.append("Detected plugin version: " + version + ".")
    lines.append("Decky is optional. These results do not affect desktop setup or install any software.")
    lines.append("Decky installation and recovery: " + DECKY_GUIDE_URL)
    lines.append("Button Buddy plugin guide: " + PLUGIN_GUIDE_URL)
    return "\n".join(lines)
