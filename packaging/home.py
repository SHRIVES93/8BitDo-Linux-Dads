"""Stage, activate and recover a per-user installation. Never run as root."""
from contextlib import suppress
import fcntl
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

BASE = Path.home() / ".local"
CONF = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
DATA = Path(os.environ.get("XDG_DATA_HOME") or BASE / "share")
STATE = Path(os.environ.get("XDG_STATE_HOME") or BASE / "state") / "button-buddy"
APP = BASE / "lib/8bitdo-linux"
CMD = BASE / "bin/8bitdo-linux"
ALIAS = BASE / "bin/button-buddy"
UNIT = CONF / "systemd/user/resume-display.service"
DESKTOP = DATA / "applications/8bitdo-linux.desktop"
CONFIG = CONF / "resume-display/config"
SHORTCUT = DATA / "kglobalaccel/io.github.SHRIVES93.RefreshTV.desktop"
MANIFEST = ".button-buddy-sha256"


def private_file(name):
    fd = os.open(STATE / name, os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    return os.fdopen(fd, "a", encoding="utf-8")


def record(event):
    # Only fixed stage names. No settings, environment, output or device details.
    with private_file("install.log") as log:
        print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), event, file=log)


def systemctl(*args, check=True):
    return subprocess.run(["systemctl", "--user", *args], timeout=60, check=check).returncode == 0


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
    for path, target in ((CMD, str(APP / "bin/8bitdo-linux")), (ALIAS, "8bitdo-linux")):
        require_owned(path, path.is_symlink() and os.readlink(path) == target)
    for path in (UNIT, DESKTOP, CONFIG):
        require_owned(path, not path.is_symlink() and path.is_file())
    if UNIT.exists():
        require_owned(UNIT, UNIT.read_text() in (unit_text, unit_text.replace("Button Buddy ’95", "8BitDo Linux")))
    if DESKTOP.exists():
        require_owned(DESKTOP, DESKTOP.read_text() == desktop_text)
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
    shutil.copytree("assets/controllers", app / "assets/controllers")
    subprocess.run(["bash", "packaging/install-python.sh", str(app)], check=True)
    subprocess.run([app / "bin/8bitdo-linux", "config"], stdout=subprocess.DEVNULL, check=True)
    (app / MANIFEST).write_text(fingerprint(app))


def backup_settings():
    if CONFIG.exists():
        with tempfile.NamedTemporaryFile(dir=CONFIG.parent, prefix="config.backup-", delete=False) as backup:
            backup.write(CONFIG.read_bytes())
        print(f"Saved settings in {backup.name}")


class Changes:
    """Rename originals on their own filesystem, including custom XDG paths."""

    def __init__(self):
        self.moves = []

    def reserve(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        store = Path(tempfile.mkdtemp(dir=path.parent, prefix=".button-buddy-"))
        saved = store / path.name
        if os.path.lexists(path):
            path.rename(saved)
        self.moves.append((path, saved))

    def rollback(self):
        for path, saved in reversed(self.moves):
            if os.path.lexists(path):
                path.rename(saved.parent / "failed")
            if os.path.lexists(saved):
                saved.rename(path)
            shutil.rmtree(saved.parent)

    def finish(self):
        for path, saved in self.moves:
            if path == APP and saved.exists() and not (saved / MANIFEST).exists():
                print(f"Preserved the previous untracked application files in {saved}")
            else:
                shutil.rmtree(saved.parent)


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
    old = UNIT.exists()
    active = old and systemctl("is-active", "--quiet", UNIT.name, check=False)
    enabled = old and systemctl("is-enabled", "--quiet", UNIT.name, check=False)
    if not removing:
        if not old:
            fragment = subprocess.run(["systemctl", "--user", "show", UNIT.name, "--property=FragmentPath",
                                       "--value"], capture_output=True, text=True, timeout=10)
            if fragment.stdout.strip():
                raise ValueError("Another installation provides this service. Remove it before installing at home.")
        stage(tmp / "app")
        gui = subprocess.run([sys.executable, "-I", "-c", "import tkinter"],
                             stderr=subprocess.DEVNULL).returncode == 0
        backup_settings()
    changes = Changes()
    activating = False
    try:
        if removing:
            if old:
                activating = True
                systemctl("disable", "--now", UNIT.name)
            entry = CONF / "autostart/io.github.SHRIVES93.ButtonBuddy.Restore.desktop"
            if entry.is_file() and (APP / "src/button_buddy/startup.py").is_file():
                subprocess.run([APP / "bin/8bitdo-linux", "startup", "disable"], check=True)
            if SHORTCUT.is_file() and b"X-8BitDo-Linux-Shortcut=" in SHORTCUT.read_bytes():
                subprocess.run([APP / "bin/8bitdo-linux", "shortcut", "remove", "--apply"], check=True)
        for path in (CMD, ALIAS, UNIT, DESKTOP, APP):
            changes.reserve(path)
        if removing:
            if old:
                systemctl("daemon-reload")
        else:
            (tmp / "app").rename(APP)
            CMD.symlink_to(APP / "bin/8bitdo-linux")
            ALIAS.symlink_to("8bitdo-linux")
            if not CONFIG.exists():
                changes.reserve(CONFIG)
                CONFIG.write_bytes((APP / "config/resume-display.conf.example").read_bytes())
            UNIT.write_text(unit_text)
            if gui:
                DESKTOP.write_bytes(desktop.read_bytes())
            else:
                print("For the desktop launcher, rerun ./install.sh --features gui.")
            activating = True
            if (not old and action != "stage-desktop") or (enabled and active):
                subprocess.run([CMD, "enable"], check=True)
            else:
                systemctl("daemon-reload")
                if active:
                    systemctl("restart", UNIT.name)
    except BaseException:
        # Recover files even if systemd is offline.
        if activating and not old:
            # Disable while the newly created unit is still visible.
            with suppress(OSError, subprocess.SubprocessError):
                systemctl("disable", "--now", UNIT.name, check=False)
        changes.rollback()
        record("files-restored")
        if activating:
            systemctl("daemon-reload")
            if enabled:
                systemctl("enable", UNIT.name)
            if active:
                systemctl("restart", UNIT.name)
        record("rolled-back")
        print("Restored the previous installation.", file=sys.stderr)
        raise
    changes.finish()
    if removing:
        print(f"Kept settings in {CONFIG}")
    else:
        print(f"Installed Button Buddy ’95. Run {ALIAS} status\nSettings: {CONFIG}")


def main(action):
    if os.geteuid() == 0 or action not in ("install", "remove", "stage-desktop"):
        raise ValueError("Use install.sh or uninstall.sh as your regular user.")
    if not all(path.is_absolute() for path in (BASE, CONF, DATA, STATE)):
        raise ValueError("Home and XDG directories must be absolute paths.")
    os.umask(0o077)
    STATE.mkdir(parents=True, exist_ok=True)
    APP.parent.mkdir(parents=True, exist_ok=True)
    with private_file("install.lock") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record(action)
        try:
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
