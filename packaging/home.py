"""Stage, activate and recover a per-user installation. Never run as root."""
from contextlib import suppress
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import uuid

BASE = Path.home() / ".local"
CONF = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
DATA = Path(os.environ.get("XDG_DATA_HOME") or BASE / "share")
STATE = Path(os.environ.get("XDG_STATE_HOME") or BASE / "state") / "button-buddy"
APP = BASE / "lib/8bitdo-linux"
CMD = BASE / "bin/8bitdo-linux"
PUDGYPAD = BASE / "bin/pudgypad"
ALIAS = BASE / "bin/button-buddy"
UNIT = CONF / "systemd/user/resume-display.service"
DESKTOP = DATA / "applications/8bitdo-linux.desktop"
CONFIG = CONF / "resume-display/config"
SHORTCUT = DATA / "kglobalaccel/io.github.SHRIVES93.RefreshTV.desktop"
MANIFEST = ".button-buddy-sha256"
JOURNAL = "install-transaction.json"
JOURNAL_LIMIT = 32768
TARGETS = {"command": CMD, "alias": ALIAS, "pudgypad": PUDGYPAD, "unit": UNIT, "desktop": DESKTOP,
           "app": APP, "config": CONFIG}


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def make_directory(path):
    if not path.exists():
        make_directory(path.parent)
        path.mkdir(mode=0o700)
        sync_directory(path.parent)
    if not path.is_dir():
        raise ValueError(f"Expected a directory at {path}.")


def sync_tree(path):
    """Flush new contents before any rename makes them live."""
    if path.is_symlink():
        return
    if path.is_dir():
        for child in path.iterdir():
            sync_tree(child)
        sync_directory(path)
    else:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as data:
            os.fsync(data.fileno())


def private_fd(path, flags):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_nlink != 1 or info.st_mode & 0o077):
        os.close(fd)
        raise ValueError(f"Expected a private, regular file at {path}. Left unchanged.")
    return fd


def private_file(name):
    fd = private_fd(STATE / name, os.O_CREAT | os.O_APPEND | os.O_WRONLY)
    return os.fdopen(fd, "a", encoding="utf-8")


def record(event):
    # Only fixed stage names. No settings, environment, output or device details.
    with private_file("install.log") as log:
        print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), event, file=log)


def systemctl(*args, check=True):
    return subprocess.run(["systemctl", "--user", *args], timeout=60, check=check).returncode == 0


def listener_state():
    result = subprocess.run(["systemctl", "--user", "show", UNIT.name,
                             "--property=LoadState,ActiveState,UnitFileState"],
                            capture_output=True, text=True, timeout=10, check=True)
    state = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    if (state.get("LoadState") != "loaded" or state.get("ActiveState") not in ("active", "inactive", "failed")
            or state.get("UnitFileState") not in ("enabled", "disabled")):
        raise ValueError("Cannot safely preserve the listener state. Check the user service before retrying.")
    return state["UnitFileState"] == "enabled", state["ActiveState"] == "active"


def fingerprint(directory):
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path == directory / MANIFEST:
            continue
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unexpected item in the application directory at {path}.")
        digest.update(os.fsencode(path.relative_to(directory)) + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest() if path.is_file() else b"directory")
    return digest.hexdigest()


def require_owned(path, valid):
    if os.path.lexists(path) and not valid:
        raise ValueError(f"Unrecognized or edited {path}. Move it aside before trying again.")


def check_paths(unit_text, desktop_text):
    for path, target in ((CMD, str(APP / "bin/8bitdo-linux")), (ALIAS, "8bitdo-linux"), (PUDGYPAD, "8bitdo-linux")):
        require_owned(path, path.is_symlink() and os.readlink(path) == target)
    for path in (UNIT, DESKTOP, CONFIG):
        require_owned(path, not path.is_symlink() and path.is_file())
    if UNIT.exists():
        require_owned(UNIT, UNIT.read_text() in (unit_text, unit_text.replace("PudgyPad", "Button Buddy ’95"),
                                                 unit_text.replace("PudgyPad", "8BitDo Linux")))
    if DESKTOP.exists():
        require_owned(DESKTOP, DESKTOP.read_text() in (desktop_text, desktop_text.replace("Name=PudgyPad\n", "Name=Button Buddy ’95\n")))
    require_owned(APP, APP.is_dir() and not APP.is_symlink())
    if APP.exists():
        actual = fingerprint(APP)
        stamp = APP / MANIFEST
        require_owned(stamp, stamp.is_file() and not stamp.is_symlink())
        if stamp.exists():
            require_owned(APP, stamp.read_text() == actual)
        else:
            # Pre-manifest installs leave their old tree intact in a private backup.
            require_owned(APP, CMD.is_symlink() and all((APP / path).is_file() for path in
                          ("bin/8bitdo-linux", "VERSION", "config/resume-display.conf.example")))


def stage(app):
    for folder in ("bin", "assets/mascot", "config", "systemd/user"):
        (app / folder).mkdir(parents=True, exist_ok=True)
    for name in ("systemd/user/resume-display.service.in", "bin/8bitdo-linux", "bin/dependencies", "VERSION", "LICENSE",
                 "config/resume-display.conf.example", "assets/8bitdo-linux-icon.png", "assets/mascot/dad.png"):
        shutil.copy(name, app / name)
    commit = Path("BUILD_COMMIT")
    if os.path.lexists(commit):
        if (commit.is_symlink() or not commit.is_file()
                or not re.fullmatch(r"[a-f0-9]{40}\n", commit.read_text())):
            raise ValueError("Invalid BUILD_COMMIT in this release. Use an intact release archive.")
        shutil.copyfile(commit, app / commit.name)
    for image in Path("assets").glob("steam-*.webp"):
        shutil.copy(image, app / image)
    shutil.copytree("assets/controllers", app / "assets/controllers")
    subprocess.run(["bash", "packaging/install-python.sh", str(app)], check=True)
    subprocess.run([sys.executable, "-IB", "packaging/install-web.py", str(app)], check=True)
    subprocess.run([app / "bin/8bitdo-linux", "config"], stdout=subprocess.DEVNULL, check=True)
    (app / MANIFEST).write_text(fingerprint(app))


def backup_settings():
    if CONFIG.exists():
        with tempfile.NamedTemporaryFile(dir=CONFIG.parent, prefix="config.backup-", delete=False) as backup:
            backup.write(CONFIG.read_bytes())
            backup.flush()
            os.fsync(backup.fileno())
        sync_directory(CONFIG.parent)
        print(f"Saved settings in {backup.name}")


def inode(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    return [info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode)]


def directory_inode(path):
    info = path.stat()
    return [info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode)]


def identity(path):
    item = inode(path)
    if item is None:
        return None
    if item[2] == stat.S_IFLNK:
        contents = os.fsencode(os.readlink(path))
    elif item[2] == stat.S_IFREG:
        contents = path.read_bytes()
    elif item[2] == stat.S_IFDIR:
        contents = fingerprint(path).encode("ascii")
        stamp = path / MANIFEST
        if os.path.lexists(stamp):
            if stamp.is_symlink() or not stamp.is_file():
                raise ValueError(f"Unexpected application manifest at {stamp}. Left unchanged.")
            contents += b"\0" + stamp.read_bytes()
    else:
        raise ValueError(f"Unexpected item at {path}. Left unchanged.")
    return [*item, hashlib.sha256(contents).hexdigest()]


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field in the installation recovery journal.")
        result[key] = value
    return result


class Changes:
    """Bounded write-ahead journal; originals stay on their own filesystems.

    Journal paths are fixed identifiers, never instructions supplied by the file.
    A replacement is durable and identified before an original can move. Inode
    and content checks distinguish an interrupted rename from somebody's edits.
    Rollback is replayable; a durable commit changes replay to cleanup only.
    """

    def __init__(self, action, old, enabled, active):
        self.data = {"version": 1, "id": uuid.uuid4().hex, "roots": self.roots(),
                     "action": action, "phase": "changing", "activation": False,
                     "service": {"old": old, "enabled": enabled, "active": active},
                     "entries": []}
        self.save()

    @staticmethod
    def roots():
        return {name: str(path) for name, path in
                (("base", BASE), ("config", CONF), ("data", DATA), ("state", STATE))}

    @classmethod
    def load(cls):
        if not os.path.lexists(STATE / JOURNAL):
            return None
        with os.fdopen(private_fd(STATE / JOURNAL, os.O_RDONLY), "rb") as source:
            raw = source.read(JOURNAL_LIMIT + 1)
        if len(raw) > JOURNAL_LIMIT:
            raise ValueError("Installation recovery journal is too large. Left unchanged.")
        data = json.loads(raw, object_pairs_hook=_unique_object)
        valid = (isinstance(data, dict)
                 and set(data) == {"version", "id", "roots", "action", "phase", "activation", "service", "entries"}
                 and type(data["version"]) is int and data["version"] == 1
                 and isinstance(data["id"], str) and re.fullmatch(r"[a-f0-9]{32}", data["id"])
                 and data["roots"] == cls.roots()
                 and data["action"] in ("install", "remove", "stage-desktop")
                 and data["phase"] in ("changing", "restoring", "files-restored", "restored", "committed")
                 and type(data["activation"]) is bool
                 and isinstance(data["service"], dict)
                 and set(data["service"]) == {"old", "enabled", "active"}
                 and all(type(value) is bool for value in data["service"].values())
                 and (data["service"]["old"] or not (data["service"]["enabled"] or data["service"]["active"]))
                 and isinstance(data["entries"], list) and len(data["entries"]) <= len(TARGETS))
        seen = set()
        if valid:
            for entry in data["entries"]:
                if (not isinstance(entry, dict)
                        or set(entry) != {"name", "parent", "store", "original", "replacement", "preserve"}
                        or not isinstance(entry["name"], str) or entry["name"] not in TARGETS
                        or entry["name"] in seen or type(entry["preserve"]) is not bool
                        or (entry["preserve"] and entry["name"] != "app")
                        or not cls.valid_inode(entry["parent"], directory=True)
                        or (entry["store"] is not None and not cls.valid_inode(entry["store"], directory=True))
                        or any(value is not None and not cls.valid_identity(value, entry["name"])
                               for value in (entry["original"], entry["replacement"]))
                        or (entry["store"] is None and entry["replacement"] is not None)
                        or (entry["name"] == "config" and entry["original"] is not None)
                        or (data["action"] == "remove" and entry["replacement"] is not None)):
                    valid = False
                    break
                seen.add(entry["name"])
            if data["activation"] and not {"command", "alias", "unit", "desktop", "app"} <= seen:
                valid = False
        if not valid:
            raise ValueError("Unsupported or invalid installation recovery journal. "
                             "Use the release that created it and the same home/XDG directories; files were left unchanged.")
        transaction = cls.__new__(cls)
        transaction.data = data
        return transaction

    @staticmethod
    def valid_inode(value, directory=False):
        return (isinstance(value, list) and len(value) == 3
                and all(type(number) is int and number >= 0 for number in value)
                and value[2] in ((stat.S_IFDIR,) if directory else (stat.S_IFDIR, stat.S_IFREG, stat.S_IFLNK)))

    @classmethod
    def valid_identity(cls, value, name):
        kind = stat.S_IFDIR if name == "app" else stat.S_IFLNK if name in ("command", "alias", "pudgypad") else stat.S_IFREG
        return (isinstance(value, list) and len(value) == 4 and cls.valid_inode(value[:3])
                and value[2] == kind and isinstance(value[3], str)
                and re.fullmatch(r"[a-f0-9]{64}", value[3]))

    def save(self):
        payload = (json.dumps(self.data, sort_keys=True) + "\n").encode("utf-8")
        if len(payload) > JOURNAL_LIMIT:
            raise ValueError("Installation recovery journal is too large.")
        pending = STATE / (JOURNAL + ".next")
        if os.path.lexists(pending):
            os.close(private_fd(pending, os.O_RDONLY))
            pending.unlink()
        with os.fdopen(private_fd(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL), "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(pending, STATE / JOURNAL)
        sync_directory(STATE)

    def mark(self, phase):
        self.data["phase"] = phase
        self.save()

    def activate(self):
        self.data["activation"] = True
        self.save()

    def paths(self, entry):
        path = TARGETS[entry["name"]]
        store = path.parent / f".button-buddy-{self.data['id']}-{entry['name']}"
        return path, store, store / path.name, store / "replacement"

    def check_store(self, entry, *, cleaning=False):
        path, store, saved, replacement = self.paths(entry)
        if directory_inode(path.parent) != entry["parent"]:
            raise ValueError(f"Installation directory changed at {path.parent}. Left unchanged.")
        actual = inode(store)
        if actual is None:
            if entry["store"] is not None and not cleaning:
                raise ValueError(f"Missing installation backup at {store}. Left unchanged.")
            return False
        info = store.lstat()
        if (actual[2] != stat.S_IFDIR or info.st_uid != os.geteuid() or info.st_mode & 0o077
                or (entry["store"] is not None and actual != entry["store"])):
            raise ValueError(f"Installation backup changed at {store}. Left unchanged.")
        children = {child.name for child in store.iterdir()}
        allowed = {saved.name, replacement.name} if entry["store"] is not None else set()
        if not children <= allowed:
            raise ValueError(f"Unrecognized files in installation backup at {store}. Left unchanged.")
        return True

    @staticmethod
    def move(source, destination):
        source.rename(destination)
        sync_directory(destination.parent)
        sync_directory(source.parent)

    def prepare(self, name, source=None, *, text=None, link=None):
        path = TARGETS[name]
        make_directory(path.parent)
        entry = {"name": name, "parent": directory_inode(path.parent), "store": None,
                 "original": identity(path), "replacement": None,
                 "preserve": name == "app" and path.exists() and not (path / MANIFEST).exists()}
        self.data["entries"].append(entry)
        self.save()
        _, store, _, replacement = self.paths(entry)
        store.mkdir(mode=0o700)
        sync_directory(store.parent)
        entry["store"] = inode(store)
        self.save()
        if source is not None:
            if source.is_dir():
                # Renaming preserves the tree's identity. Record it first so
                # even a kill immediately after the move leaves known cleanup
                # contents, rather than an unrecognized private directory.
                sync_tree(source)
                entry["replacement"] = identity(source)
                self.save()
                self.move(source, replacement)
            else:
                shutil.copyfile(source, replacement)
        elif text is not None:
            replacement.write_text(text)
        elif link is not None:
            replacement.symlink_to(link)
        if os.path.lexists(replacement):
            sync_tree(replacement)
            sync_directory(store)
            actual = identity(replacement)
            if entry["replacement"] is not None and actual != entry["replacement"]:
                raise ValueError(f"Installation replacement changed at {replacement}. Left unchanged.")
            entry["replacement"] = actual
            self.save()

    def replace(self):
        for entry in self.data["entries"]:
            self.check_store(entry)
            path, _, saved, replacement = self.paths(entry)
            if identity(path) != entry["original"] or identity(replacement) != entry["replacement"]:
                raise ValueError(f"Installation files changed at {path}. Left unchanged.")
            if entry["original"] is not None:
                self.move(path, saved)
            if entry["replacement"] is not None:
                self.move(replacement, path)

    def verify_restore(self):
        for entry in self.data["entries"]:
            self.check_store(entry)
            path, _, saved, replacement = self.paths(entry)
            current, backup = identity(path), identity(saved)
            original, new = entry["original"], entry["replacement"]
            if backup is not None and backup != original:
                raise ValueError(f"Installation backup changed at {saved}. Left unchanged.")
            if backup is None and current == original:
                continue
            if (backup is None and original is not None) or current not in (None, new):
                raise ValueError(f"Installation files changed at {path}. Left unchanged.")
            if current is not None and os.path.lexists(replacement):
                raise ValueError(f"Conflicting installation backup at {replacement}. Left unchanged.")

    def restore_files(self):
        self.verify_restore()
        self.mark("restoring")
        for entry in reversed(self.data["entries"]):
            self.check_store(entry)
            path, _, saved, replacement = self.paths(entry)
            current, backup = identity(path), identity(saved)
            original, new = entry["original"], entry["replacement"]
            if backup is not None and backup != original:
                raise ValueError(f"Installation backup changed at {saved}. Left unchanged.")
            if backup is None and current == original:
                continue  # Not yet moved, or already restored by an earlier attempt.
            if (backup is None and original is not None) or current not in (None, new):
                raise ValueError(f"Installation files changed at {path}. Left unchanged.")
            if current is not None:
                if os.path.lexists(replacement):
                    raise ValueError(f"Conflicting installation backup at {replacement}. Left unchanged.")
                self.move(path, replacement)
            if backup is not None:
                self.move(saved, path)
        self.mark("files-restored")

    def rollback(self):
        self.verify_restore()
        service = self.data["service"]
        disabled = False
        if self.data["activation"] and not service["old"]:
            # Disable while the fresh unit is visible. Files must still recover
            # when the desktop manager has gone away.
            with suppress(OSError, subprocess.SubprocessError):
                disabled = systemctl("disable", "--now", UNIT.name)
        self.restore_files()
        record("files-restored")
        if self.data["activation"]:
            if not service["old"] and not disabled:
                # The first attempt may have restored files while systemd was
                # offline. Temporarily expose our identified unit for disable;
                # the journal can replay this rename if interrupted again.
                entry = next(item for item in self.data["entries"] if item["name"] == "unit")
                _, _, _, replacement = self.paths(entry)
                if identity(replacement) != entry["replacement"] or os.path.lexists(UNIT):
                    raise ValueError("Cannot safely finish listener recovery. Keep the installation journal.")
                self.mark("restoring")
                self.move(replacement, UNIT)
                try:
                    systemctl("disable", "--now", UNIT.name)
                finally:
                    self.move(UNIT, replacement)
                self.mark("files-restored")
            systemctl("daemon-reload")
            if service["old"]:
                systemctl("enable" if service["enabled"] else "disable", UNIT.name)
                systemctl("restart" if service["active"] else "stop", UNIT.name)
        self.mark("restored")
        self.finish()
        record("rolled-back")
        print("Restored the previous installation.", file=sys.stderr)

    def verify_cleanup(self, entry):
        if not self.check_store(entry, cleaning=True):
            return False
        _, _, saved, replacement = self.paths(entry)
        for path, expected in ((saved, entry["original"]), (replacement, entry["replacement"])):
            actual = identity(path)
            if actual is not None and actual != expected:
                raise ValueError(f"Installation backup changed at {path}. Keep the journal and review it locally.")
        return True

    def finish(self):
        if self.data["phase"] not in ("committed", "restored"):
            raise ValueError("Installation is not ready for backup cleanup.")
        # Inspect every backup before discarding any of them. A committed app
        # does not authorize deleting files edited after an interruption.
        for entry in self.data["entries"]:
            self.verify_cleanup(entry)
        for entry in self.data["entries"]:
            if not self.verify_cleanup(entry):
                continue
            _, store, saved, _ = self.paths(entry)
            if self.data["phase"] == "committed" and entry["preserve"]:
                print(f"Preserved the previous untracked application files in {saved}")
            else:
                shutil.rmtree(store)
                sync_directory(store.parent)
        (STATE / JOURNAL).unlink()
        sync_directory(STATE)


def recover():
    changes = Changes.load()
    if changes is None:
        return False
    record("recovery-started")
    if changes.data["phase"] in ("committed", "restored"):
        changes.finish()
    else:
        changes.rollback()
    record("recovery-complete")
    return True


def update(action, tmp):
    desktop = tmp / DESKTOP.name
    subprocess.run([sys.executable, "-B", "desktop/launcher.py", str(BASE), str(desktop)], check=True)
    unit_text = Path("systemd/user/resume-display.service.in").read_text().replace(
        "@BIN@", "%h/.local/bin/8bitdo-linux")
    check_paths(unit_text, desktop.read_text())
    removing = action == "remove"
    if removing and not APP.exists():
        print("No home installation found.")
        return
    # The installer lock already excludes new normal launches. Stop only a
    # browser service that has published its private runtime metadata; older
    # releases and CLI-only installs have no browser service to coordinate.
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    if ((APP / "src/button_buddy/browser_launch.py").is_file()
            and os.path.lexists(runtime / "button-buddy/service.json")):
        subprocess.run([APP / "bin/8bitdo-linux", "web-stop"], check=True, timeout=60,
                       env=dict(os.environ, XDG_RUNTIME_DIR=str(runtime)))
    old = UNIT.exists()
    enabled, active = listener_state() if old else (False, False)
    if not removing:
        if not old:
            fragment = subprocess.run(["systemctl", "--user", "show", UNIT.name, "--property=FragmentPath",
                                       "--value"], capture_output=True, text=True, timeout=10, check=True)
            if fragment.stdout.strip():
                raise ValueError("Another installation provides this service. Remove it before installing at home.")
        stage(tmp / "app")
        backup_settings()
    changes = Changes(action, old, enabled, active)
    try:
        if removing:
            for name in ("command", "alias", "pudgypad", "unit", "desktop", "app"):
                changes.prepare(name)
        else:
            changes.prepare("command", link=APP / "bin/8bitdo-linux")
            changes.prepare("alias", link="8bitdo-linux")
            changes.prepare("pudgypad", link="8bitdo-linux")
            changes.prepare("unit", text=unit_text)
            changes.prepare("desktop", source=desktop)
            changes.prepare("app", source=tmp / "app")
            if not CONFIG.exists():
                changes.prepare("config", source=Path("config/resume-display.conf.example"))
        if removing:
            if old:
                changes.activate()
                systemctl("disable", "--now", UNIT.name)
            entry = CONF / "autostart/io.github.SHRIVES93.ButtonBuddy.Restore.desktop"
            if entry.is_file() and (APP / "src/button_buddy/startup.py").is_file():
                subprocess.run([APP / "bin/8bitdo-linux", "startup", "disable"], check=True)
            if SHORTCUT.is_file() and b"X-8BitDo-Linux-Shortcut=" in SHORTCUT.read_bytes():
                subprocess.run([APP / "bin/8bitdo-linux", "shortcut", "remove", "--apply"], check=True)
        changes.replace()
        if removing:
            if old:
                systemctl("daemon-reload")
        else:
            changes.activate()
            # Installing binaries must not rewrite a login profile through the
            # CLI's preference tracking, especially before activation commits.
            systemctl("daemon-reload")
            if (not old and action != "stage-desktop") or (enabled and active):
                systemctl("enable", UNIT.name)
                systemctl("restart", UNIT.name)
            elif active:
                systemctl("restart", UNIT.name)
        changes.mark("committed")
    except BaseException:
        if changes.data["phase"] != "committed":
            changes.rollback()
        raise
    changes.finish()
    if removing:
        print(f"Kept settings in {CONFIG}")
    else:
        print(f"Installed PudgyPad. Run {PUDGYPAD} status\nSettings: {CONFIG}")


def main(action):
    if os.geteuid() == 0 or action not in ("install", "remove", "stage-desktop", "recover"):
        raise ValueError("Use install.sh or uninstall.sh as your regular user.")
    if not all(path.is_absolute() for path in (BASE, CONF, DATA, STATE)):
        raise ValueError("Home and XDG directories must be absolute paths.")
    os.umask(0o077)
    make_directory(STATE.parent)
    STATE.mkdir(mode=0o700, exist_ok=True)
    state = STATE.lstat()
    if not stat.S_ISDIR(state.st_mode) or state.st_uid != os.geteuid():
        raise ValueError(f"Expected a private state directory at {STATE}. Left unchanged.")
    STATE.chmod(0o700)
    sync_directory(STATE.parent)
    make_directory(APP.parent)
    with private_file("install.lock") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record(action)
        try:
            found = recover()
            if action == "recover":
                if not found:
                    print("No interrupted home installation to recover.")
            else:
                with tempfile.TemporaryDirectory(dir=APP.parent) as temp:
                    update(action, Path(temp))
        except BaseException:
            record("failed")
            raise
        record("complete")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"{error}\nCheck {STATE / 'install.log'} and the user service journal.")
