"""Exercise private home installs with a fake desktop manager and staged CLI."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(os.geteuid() == 0, "Home setup requires a regular user")
class HomeRecoveryTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.checkout = Path(work.name) / "checkout"
        self.home = Path(work.name) / "home folder"
        self.app = self.home / ".local/lib/8bitdo-linux"
        self.cmd = self.home / ".local/bin/8bitdo-linux"
        self.alias = self.cmd.with_name("button-buddy")
        self.config = self.home / "custom-config/resume-display/config"
        self.unit = self.home / "custom-config/systemd/user/resume-display.service"
        self.desktop = self.home / "custom-data/applications/8bitdo-linux.desktop"
        self.log = self.home / "custom-state/button-buddy/install.log"
        self.cmd.parent.mkdir(parents=True)
        self.env = {"PATH": f"{self.cmd.parent}:{os.environ['PATH']}", "HOME": str(self.home),
                    "XDG_CONFIG_HOME": str(self.home / "custom-config"),
                    "XDG_STATE_HOME": str(self.home / "custom-state"),
                    "XDG_DATA_HOME": str(self.home / "custom-data")}
        for name in ("packaging/home.py", "systemd/user/resume-display.service.in",
                     "desktop/launcher.py", "desktop/8bitdo-linux.desktop", "VERSION",
                     "LICENSE", "config/resume-display.conf.example", "assets/8bitdo-linux-icon.png", "assets/mascot/dad.png"):
            dest = self.checkout / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, dest)
        shutil.copytree(ROOT / "assets/controllers", self.checkout / "assets/controllers")
        # Use the actual launcher with the checkout's Python modules.
        for package in ("bitdo", "src"):
            if (ROOT / package).is_dir():
                (self.checkout / package).symlink_to(ROOT / package)
        (self.checkout / "bin").mkdir()
        (self.checkout / "packaging/install-python.sh").write_text(
            'echo complete > "$1/module"\n')
        self.program(self.checkout / "bin/8bitdo-linux", """
            if [ "$1" = enable ]; then
              systemctl --user enable resume-display.service || exit 1
              systemctl --user restart resume-display.service || exit 1
            elif [ "$1" = shortcut ]; then
              exit 7
            fi
        """)
        self.program(self.checkout / "bin/dependencies", "exit 0")
        self.program(self.cmd.parent / "systemctl", """
            echo "$*" >> "$HOME/actions"
            case "$2" in
              restart) if [ -e "$HOME/fail-once" ]; then rm "$HOME/fail-once"; exit 11; fi ;;
              is-active|is-enabled) test ! -e "$HOME/disabled" ;;
            esac
        """)

    @staticmethod
    def program(path, script):
        path.write_text("#!/bin/sh\n" + script + "\n")
        path.chmod(0o755)

    def invoke(self, action="install", success=True):
        proc = subprocess.run([sys.executable, "-IB", "packaging/home.py", action],
                              cwd=self.checkout, env=self.env, timeout=30,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode == 0, success, proc.stderr + proc.stdout)
        return proc

    def test_success_preserves_settings_and_removes_only_owned_paths(self):
        self.invoke()
        self.config.write_text("# private note\nRESUME_DELAY=4\n")
        self.assertEqual(os.readlink(self.alias), "8bitdo-linux")
        (self.checkout / "VERSION").write_text("0.17.0\n")
        (self.cmd.parent / "refresh-tv.sh").write_text("personal shortcut")
        self.invoke()
        backup, = self.config.parent.glob("config.backup-*")
        self.assertEqual(backup.read_bytes(), self.config.read_bytes())
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.assertEqual((self.app / "VERSION").read_text(), "0.17.0\n")
        self.invoke("remove")
        self.assertEqual(self.config.read_bytes(), backup.read_bytes())
        self.assertNotIn("private note", self.log.read_text())
        self.assertEqual(self.log.stat().st_mode & 0o777, 0o600)
        for path in (self.alias, self.cmd, self.app, self.unit, self.desktop):
            self.assertFalse(os.path.lexists(path), path)
        self.assertEqual((self.cmd.parent / "refresh-tv.sh").read_text(), "personal shortcut")

    def test_failed_upgrade_restores_previous_files_and_service(self):
        self.invoke()
        photo = next((self.app / "assets/controllers").glob("*.png"))
        saved = {path: path.read_bytes() for path in
                 (self.cmd, self.unit, self.config, self.app / "VERSION", photo,
                  self.app / "assets/controllers/manifest.json")}
        (self.checkout / "VERSION").write_text("0.17.0\n")
        (self.checkout / "assets/controllers" / photo.name).write_bytes(b"changed photo")
        (self.checkout / "assets/controllers/manifest.json").write_text('{"updated": true}\n')
        (self.home / "fail-once").touch()
        self.invoke(success=False)
        for path, contents in saved.items():
            self.assertEqual(path.read_bytes(), contents)
        self.assertIn("rolled-back", self.log.read_text())
        self.assertEqual((self.home / "actions").read_text().count(" restart "), 3)
        self.assertTrue(self.alias.is_file())

    def test_controller_photos_and_provenance_follow_home_upgrades(self):
        self.invoke()
        source = self.checkout / "assets/controllers"
        installed = self.app / "assets/controllers"

        def files(directory):
            return {path.relative_to(directory): path.read_bytes() for path in directory.rglob("*")
                    if path.is_file()}

        expected = files(source)
        self.assertTrue(any(path.suffix == ".png" for path in expected))
        self.assertIn(Path("manifest.json"), expected)
        self.assertIn(Path("README.md"), expected)
        self.assertEqual(files(installed), expected)
        photo = next(source.glob("*.png"))
        photo.unlink()
        (source / "manifest.json").write_text('{"updated": true}\n')
        (source / "README.md").write_text("Updated photo attribution.\n")
        self.invoke()
        self.assertEqual(files(installed), files(source))
        self.assertFalse((installed / photo.name).exists())

    def test_failed_first_install_removes_only_new_files(self):
        (self.home / "fail-once").touch()
        self.invoke(success=False)
        for path in (self.alias, self.cmd, self.app, self.unit, self.desktop, self.config):
            self.assertFalse(os.path.lexists(path), path)
        self.assertIn("--user disable --now", (self.home / "actions").read_text())

    def test_disabled_listener_stays_disabled_on_upgrade(self):
        self.invoke()
        (self.home / "disabled").touch()
        (self.home / "actions").write_text("")
        self.invoke()
        actions = (self.home / "actions").read_text()
        self.assertNotIn(" restart ", actions)
        self.assertNotIn(" enable ", actions)

    def test_stop_on_conflicting_commands_units_and_symlinks(self):
        for path in (self.cmd, self.alias, self.unit, self.desktop, self.config, self.app):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(self.checkout / "VERSION")
            self.invoke(success=False)
            self.assertTrue(path.is_symlink())
            path.unlink()
        self.assertFalse((self.home / "actions").exists())

    def test_modified_files_block_upgrade_and_removal(self):
        self.invoke()
        photo = next((self.app / "assets/controllers").glob("*.png"))
        for path in (self.unit, self.app / "personal-notes", photo,
                     self.app / "assets/controllers/manifest.json"):
            original = path.read_bytes() if path.is_file() else None
            path.write_text("personal notes about 8bitdo-linux")
            self.invoke(success=False)
            self.invoke("remove", success=False)
            self.assertEqual(path.read_text(), "personal notes about 8bitdo-linux")
            self.assertTrue(self.cmd.is_file())
            if original is None:
                path.unlink()
            else:
                path.write_bytes(original)

    def test_legacy_tree_is_moved_to_a_private_backup(self):
        self.invoke()
        (self.app / ".button-buddy-sha256").unlink()
        (self.app / "user-notes").write_text("keep this")
        self.invoke()
        notes, = self.app.parent.glob(".button-buddy-*/8bitdo-linux/user-notes")
        self.assertEqual(notes.read_text(), "keep this")
        self.assertFalse((self.app / "user-notes").exists())

    def test_failed_shortcut_removal_keeps_the_helper_and_restores_service(self):
        self.invoke()
        shortcut = self.home / "custom-data/kglobalaccel/io.github.SHRIVES93.RefreshTV.desktop"
        shortcut.parent.mkdir(parents=True)
        shortcut.write_text("X-8BitDo-Linux-Shortcut=Ctrl+Alt+Shift+R")
        self.invoke("remove", success=False)
        self.assertTrue(self.alias.is_file())
        self.assertTrue(self.unit.is_file())
        self.assertTrue(shortcut.is_file())
        self.assertIn("rolled-back", self.log.read_text())

    def test_dont_shadow_service_from_a_system_package(self):
        self.program(self.cmd.parent / "systemctl", 'echo /usr/lib/systemd/user/resume-display.service')
        self.invoke(success=False)
        self.assertFalse(self.unit.exists())
        self.assertFalse(self.app.exists())

    def test_desktop_install_waits_for_setup_approval(self):
        self.invoke("stage-desktop")
        actions = (self.home / "actions").read_text()
        self.assertTrue(self.unit.exists())
        self.assertIn("daemon-reload", actions)
        self.assertNotIn("--user enable", actions)
        self.assertNotIn("--user restart", actions)
