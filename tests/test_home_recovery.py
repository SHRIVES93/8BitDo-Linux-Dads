"""Exercise private home installs with a fake desktop manager and staged CLI."""
import os
import json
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
        self.pudgypad = self.cmd.with_name("pudgypad")
        self.alias = self.cmd.with_name("button-buddy")
        self.config = self.home / "custom-config/resume-display/config"
        self.unit = self.home / "custom-config/systemd/user/resume-display.service"
        self.desktop = self.home / "custom-data/applications/8bitdo-linux.desktop"
        self.log = self.home / "custom-state/button-buddy/install.log"
        self.journal = self.log.with_name("install-transaction.json")
        self.cmd.parent.mkdir(parents=True)
        self.env = {"PATH": f"{self.cmd.parent}:{os.environ['PATH']}", "HOME": str(self.home),
                    "XDG_CONFIG_HOME": str(self.home / "custom-config"),
                    "XDG_STATE_HOME": str(self.home / "custom-state"),
                    "XDG_DATA_HOME": str(self.home / "custom-data")}
        for name in ("packaging/home.py", "packaging/install-web.py", "install.sh", "systemd/user/resume-display.service.in",
                     "desktop/launcher.py", "desktop/8bitdo-linux.desktop", "VERSION",
                     "LICENSE", "requirements-web.txt", "config/resume-display.conf.example", "assets/8bitdo-linux-icon.png", "assets/mascot/dad.png"):
            dest = self.checkout / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, dest)
        shutil.copytree(ROOT / "assets/controllers", self.checkout / "assets/controllers")
        shutil.copytree(ROOT / "vendor/python", self.checkout / "vendor/python")
        for name in ("index.html", "assets/app.js", "assets/app.css", "THIRD_PARTY_LICENSES.txt"):
            path = self.checkout / "web/dist" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture " + name)
        # Use the actual launcher with the checkout's Python modules.
        for package in ("bitdo", "src"):
            if (ROOT / package).is_dir():
                (self.checkout / package).symlink_to(ROOT / package)
        (self.checkout / "bin").mkdir()
        (self.checkout / "packaging/install-python.sh").write_text(
            'echo complete > "$1/module"\nmkdir -p "$1/src/button_buddy"\n'
            'echo browser-fixture > "$1/src/button_buddy/browser_launch.py"\n')
        self.program(self.checkout / "bin/8bitdo-linux", """
            if [ "$1" = enable ]; then
              systemctl --user enable resume-display.service || exit 1
              systemctl --user restart resume-display.service || exit 1
            elif [ "$1" = shortcut ]; then
              exit 7
            elif [ "$1" = web-stop ] && [ -e "$HOME/browser-busy" ]; then
              echo "PudgyPad is still working" >&2
              exit 8
            fi
        """)
        self.program(self.checkout / "bin/dependencies", "exit 0")
        self.program(self.cmd.parent / "systemctl", """
            echo "$*" >> "$HOME/actions"
            if [ -e "$HOME/manager-offline" ]; then exit 69; fi
            case "$2" in
              restart)
                if [ -e "$HOME/fail-once" ]; then rm "$HOME/fail-once"; exit 11; fi
                rm -f "$HOME/inactive" ;;
              stop) touch "$HOME/inactive" ;;
              enable) rm -f "$HOME/disabled" ;;
              disable)
                test -f "$XDG_CONFIG_HOME/systemd/user/resume-display.service" || exit 5
                touch "$HOME/disabled"
                if [ "$3" = --now ]; then touch "$HOME/inactive"; fi ;;
              is-active) test ! -e "$HOME/inactive" ;;
              is-enabled) test ! -e "$HOME/disabled" ;;
              show)
                if [ "$4" = --property=LoadState,ActiveState,UnitFileState ]; then
                  echo LoadState=loaded
                  if [ -e "$HOME/inactive" ]; then echo ActiveState=inactive; else echo ActiveState=active; fi
                  if [ -e "$HOME/disabled" ]; then echo UnitFileState=disabled; else echo UnitFileState=enabled; fi
                fi ;;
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

    def crash(self, event, action="install", *, expected=91):
        # Kill the real installer process after actual filesystem/service calls.
        # No exception handler or TemporaryDirectory cleanup gets to run.
        driver = r'''
import importlib.util
import errno
import os
from pathlib import Path
import shutil
import sys

spec = importlib.util.spec_from_file_location("home_installer", "packaging/home.py")
home = importlib.util.module_from_spec(spec)
spec.loader.exec_module(home)
event = sys.argv[1]
published_app = reserved_app = fault_raised = False
def stop(point):
    if event == point:
        os._exit(91)
# Wrap pathlib itself: Python 3.9 caches os.rename/os.mkdir in its accessor,
# so patching os alone would miss the actual operations and never kill here.
rename = Path.rename
def crash_rename(source, target, *args, **kwargs):
    global published_app, reserved_app
    result = rename(source, target, *args, **kwargs)
    published_app |= Path(target) == home.APP
    reserved_app |= Path(source) == home.APP
    for name, path in home.TARGETS.items():
        if Path(source) == path:
            stop("reserved-" + name)
        if Path(target) == path:
            stop("published-" + name)
    if Path(source).name == "app" and Path(target).name == "replacement":
        stop("prepared-app")
    return result
Path.rename = crash_rename
fsync = os.fsync
def fail_sync(fd):
    global fault_raised
    path = os.readlink("/proc/self/fd/" + str(fd))
    if not fault_raised and ((event == "fail-journal-sync" and published_app
                             and path == str(home.STATE / (home.JOURNAL + ".next")))
                            or (event == "fail-backup-sync" and reserved_app)):
        fault_raised = True
        raise OSError(errno.ENOSPC, "Simulated full filesystem")
    return fsync(fd)
os.fsync = fail_sync
mkdir = Path.mkdir
def crash_mkdir(path, *args, **kwargs):
    result = mkdir(path, *args, **kwargs)
    if Path(path).name.startswith(".button-buddy-"):
        stop("created-store")
    return result
Path.mkdir = crash_mkdir
save = home.Changes.save
def crash_save(self):
    result = save(self)
    stop("phase-" + self.data["phase"])
    if self.data["activation"]:
        stop("activation-recorded")
    return result
home.Changes.save = crash_save
systemctl = home.systemctl
def crash_service(*args, **kwargs):
    result = systemctl(*args, **kwargs)
    stop("service-" + args[0])
    return result
home.systemctl = crash_service
rmtree = shutil.rmtree
def crash_cleanup(path, *args, **kwargs):
    result = rmtree(path, *args, **kwargs)
    if Path(path).name.startswith(".button-buddy-"):
        stop("cleaned-store")
    return result
shutil.rmtree = crash_cleanup
home.main(sys.argv[2])
'''
        proc = subprocess.run([sys.executable, "-IB", "-c", driver, event, action],
                              cwd=self.checkout, env=self.env, timeout=30,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, expected, proc.stderr + proc.stdout)
        if expected == 91:
            self.assertTrue(self.journal.is_file())
            self.assertEqual(self.journal.stat().st_mode & 0o777, 0o600)
            self.assertLessEqual(self.journal.stat().st_size, 32768)
        return proc

    def installed_files(self):
        paths = [self.cmd, self.alias, self.pudgypad, self.unit, self.desktop, self.config]
        if self.app.exists():
            paths.extend(path for path in self.app.rglob("*") if path.is_file())
        return {str(path): (os.readlink(path) if path.is_symlink() else path.read_bytes())
                for path in paths if os.path.lexists(path)}

    def assert_recovered(self, expected):
        self.assertEqual(self.installed_files(), expected)
        self.assertFalse(self.journal.exists())
        self.assertFalse(self.journal.with_name(self.journal.name + ".next").exists())
        self.assertFalse([path for path in self.home.rglob(".button-buddy-*") if path.is_dir()])

    def test_upgrade_button_buddy_home_install(self):
        self.invoke()
        self.pudgypad.unlink()
        for path in (self.desktop, self.unit):
            path.write_text(path.read_text().replace("PudgyPad", "Button Buddy ’95"))
        self.invoke()
        self.assertTrue(self.pudgypad.samefile(self.alias))
        self.assertIn("Name=PudgyPad", self.desktop.read_text())
        self.assertIn("Description=PudgyPad", self.unit.read_text())

    def test_success_preserves_settings_and_removes_only_owned_paths(self):
        self.invoke()
        self.assertEqual((self.app / "web/dist/index.html").read_text(), "fixture index.html")
        self.assertTrue(self.desktop.is_file())
        self.config.write_text("# private note\nRESUME_DELAY=4\n")
        self.assertEqual(os.readlink(self.pudgypad), "8bitdo-linux")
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
        for path in (self.pudgypad, self.alias, self.cmd, self.app, self.unit, self.desktop):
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

    def test_browser_work_blocks_upgrade_and_removal_before_any_replacement(self):
        self.invoke()
        expected = self.installed_files()
        runtime = self.home / "runtime"
        (runtime / "button-buddy").mkdir(parents=True)
        (runtime / "button-buddy/service.json").write_text("private runtime fixture")
        self.env["XDG_RUNTIME_DIR"] = str(runtime)
        (self.home / "browser-busy").touch()
        actions = (self.home / "actions").read_bytes()
        for action in ("install", "remove"):
            with self.subTest(action=action):
                result = self.invoke(action, success=False)
                self.assertIn("still working", result.stderr)
                self.assertEqual(self.installed_files(), expected)
                self.assertEqual((self.home / "actions").read_bytes(), actions)
                self.assertFalse(self.journal.exists())
        (self.home / "browser-busy").unlink()
        self.invoke("remove")
        self.assertFalse(self.app.exists())

    def test_incomplete_browser_bundle_cannot_replace_an_installed_app(self):
        self.invoke()
        expected = self.installed_files()
        (self.checkout / "web/dist/assets/app.js").unlink()
        result = self.invoke(success=False)
        self.assertIn("Incomplete browser bundle", result.stderr)
        self.assertEqual(self.installed_files(), expected)
        self.assertFalse(self.journal.exists())

    def test_browser_bundle_changes_roll_back_with_the_rest_of_the_app(self):
        self.invoke()
        expected = self.installed_files()
        (self.checkout / "web/dist/assets/app.js").write_text("next application")
        (self.home / "fail-once").touch()
        self.invoke(success=False)
        self.assertEqual(self.installed_files(), expected)
        self.assertFalse(self.journal.exists())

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
        for path in (self.pudgypad, self.alias, self.cmd, self.app, self.unit, self.desktop, self.config):
            self.assertFalse(os.path.lexists(path), path)
        self.assertIn("--user disable --now", (self.home / "actions").read_text())

    def test_disabled_listener_stays_disabled_on_upgrade(self):
        self.invoke()
        (self.home / "disabled").touch()
        (self.home / "inactive").touch()
        (self.home / "actions").write_text("")
        self.invoke()
        actions = (self.home / "actions").read_text()
        self.assertNotIn(" restart ", actions)
        self.assertNotIn(" enable ", actions)

    def test_stop_on_conflicting_commands_units_and_symlinks(self):
        for path in (self.cmd, self.alias, self.pudgypad, self.unit, self.desktop, self.config, self.app):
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

    def test_abrupt_upgrade_death_recovers_every_kind_of_file_boundary(self):
        self.invoke()
        self.config.write_text("# keep this comment\nRESUME_DELAY=4\n")
        original = self.installed_files()
        (self.checkout / "VERSION").write_text("next-build\n")
        for event in ("phase-changing", "created-store", "prepared-app", "reserved-command",
                      "published-alias", "published-pudgypad", "reserved-unit", "published-unit", "reserved-desktop",
                      "reserved-app", "published-app", "activation-recorded", "service-restart"):
            with self.subTest(event=event):
                self.crash(event)
                self.invoke("recover")
                self.assert_recovered(original)

    def test_abrupt_first_install_removes_new_files_and_pending_enable(self):
        for event in ("published-command", "published-config", "service-restart"):
            with self.subTest(event=event):
                self.crash(event)
                self.invoke("recover")
                self.assert_recovered({})
        self.assertTrue((self.home / "disabled").exists())
        self.assertTrue((self.home / "inactive").exists())

    def test_interrupted_recovery_can_itself_be_replayed(self):
        self.invoke()
        original = self.installed_files()
        (self.checkout / "VERSION").write_text("next-build\n")
        self.crash("service-restart")
        self.crash("published-app", "recover")
        self.crash("phase-files-restored", "recover")
        self.crash("phase-restored", "recover")
        self.invoke("recover")
        self.assert_recovered(original)

    def test_committed_upgrade_only_cleans_backups_after_abrupt_death(self):
        self.invoke()
        for event, version in (("phase-committed", "committed-build\n"), ("cleaned-store", "newer-build\n")):
            with self.subTest(event=event):
                (self.checkout / "VERSION").write_text(version)
                self.crash(event)
                committed = self.installed_files()
                self.assertEqual((self.app / "VERSION").read_text(), version)
                (self.home / "actions").write_text("")
                self.invoke("recover")
                self.assert_recovered(committed)
                self.assertEqual((self.home / "actions").read_text(), "")

    def test_cleanup_preserves_edited_originals_and_replacements_after_abrupt_death(self):
        self.invoke()
        for phase in ("committed", "restored"):
            with self.subTest(phase=phase):
                (self.checkout / "VERSION").write_text("next-build-" + phase + "\n")
                if phase == "committed":
                    self.crash("phase-committed")
                else:
                    self.crash("service-restart")
                    self.crash("phase-restored", "recover")
                live = self.installed_files()
                journal = json.loads(self.journal.read_text())
                suffix = self.app.name if phase == "committed" else "replacement"
                backup = self.app.parent / f".button-buddy-{journal['id']}-app" / suffix
                added = backup / "personal-note-after-interruption"
                added.write_text("keep this new note")
                stores = {path for path in self.home.rglob(".button-buddy-*") if path.is_dir()}
                (self.home / "actions").write_text("")
                result = self.invoke("recover", success=False)
                self.assertIn("backup changed", result.stderr)
                self.assertEqual(added.read_text(), "keep this new note")
                self.assertEqual(self.installed_files(), live)
                self.assertTrue(self.journal.is_file())
                self.assertTrue(all(path.is_dir() for path in stores))
                self.assertEqual((self.home / "actions").read_text(), "")
                added.unlink()  # Simulate user review; restore exactly the identified backup.
                self.invoke("recover")
                self.assert_recovered(live)

    def test_next_install_recovers_before_inspecting_incomplete_paths(self):
        self.invoke()
        (self.checkout / "VERSION").write_text("next-build\n")
        self.crash("reserved-app")
        self.assertFalse(self.app.exists())
        self.invoke()
        self.assertEqual((self.app / "VERSION").read_text(), "next-build\n")
        self.assertFalse(self.journal.exists())
        self.assertIn("recovery-complete", self.log.read_text())

    def test_abrupt_remove_restores_original_files_and_listener_preferences(self):
        self.invoke()
        original = self.installed_files()
        for enabled, active in ((True, True), (False, False), (True, False), (False, True)):
            with self.subTest(enabled=enabled, active=active):
                for marker, present in (("disabled", not enabled), ("inactive", not active)):
                    path = self.home / marker
                    path.touch() if present else path.unlink(missing_ok=True)
                self.crash("reserved-app", "remove")
                self.invoke("recover")
                self.assert_recovered(original)
                self.assertEqual((self.home / "disabled").exists(), not enabled)
                self.assertEqual((self.home / "inactive").exists(), not active)

    def test_files_recover_offline_and_service_recovery_stays_pending(self):
        self.invoke()
        original = self.installed_files()
        (self.checkout / "VERSION").write_text("next-build\n")
        self.crash("service-restart")
        (self.home / "manager-offline").touch()
        self.invoke("recover", success=False)
        self.assertEqual(self.installed_files(), original)
        self.assertEqual(json.loads(self.journal.read_text())["phase"], "files-restored")
        (self.home / "manager-offline").unlink()
        self.invoke("recover")
        self.assert_recovered(original)

    def test_unavailable_or_ambiguous_listener_state_does_not_start_a_transaction(self):
        self.invoke()
        original = self.installed_files()
        (self.home / "manager-offline").touch()
        self.invoke(success=False)
        self.assert_recovered(original)
        (self.home / "manager-offline").unlink()
        self.program(self.cmd.parent / "systemctl", """
            echo LoadState=loaded
            echo ActiveState=activating
            echo UnitFileState=enabled-runtime
        """)
        self.invoke(success=False)
        self.assert_recovered(original)

    def test_first_install_offline_recovery_can_disable_after_unit_was_restored(self):
        self.crash("service-restart")
        (self.home / "manager-offline").touch()
        self.invoke("recover", success=False)
        self.assertEqual(self.installed_files(), {})
        self.assertTrue(self.journal.exists())
        (self.home / "manager-offline").unlink()
        self.crash("published-unit", "recover")
        self.invoke("recover")
        self.assert_recovered({})
        self.assertTrue((self.home / "disabled").exists())
        self.assertTrue((self.home / "inactive").exists())

    def test_edited_replacement_and_backup_are_preserved_for_manual_review(self):
        self.invoke()
        self.crash("service-restart")
        journal = json.loads(self.journal.read_text())
        backup = self.unit.parent / f".button-buddy-{journal['id']}-unit" / self.unit.name
        for path in (self.unit, backup):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_text("manual edit after interruption")
                (self.home / "actions").write_text("")
                self.invoke("recover", success=False)
                self.assertEqual(path.read_text(), "manual edit after interruption")
                self.assertTrue(self.journal.exists())
                self.assertEqual((self.home / "actions").read_text(), "")
                path.write_bytes(original)
        self.invoke("recover")

    def test_unknown_corrupt_and_out_of_scope_journals_do_not_mutate_files(self):
        self.invoke()
        self.crash("reserved-app")
        original = self.journal.read_text()
        valid = json.loads(original)
        candidates = ["{", " " * 32769, original.replace('"version": 1', '"version": 99'),
                      original.replace('"name": "command"', '"name": "../../outside"'),
                      original.replace('"version": 1', '"version": 1, "version": 1')]
        wrong_roots = json.loads(original)
        wrong_roots["roots"]["config"] = str(self.home / "elsewhere")
        candidates.append(json.dumps(wrong_roots))
        snapshot = self.installed_files()
        for content in candidates:
            with self.subTest(content=content[:60]):
                self.journal.write_text(content)
                (self.home / "actions").write_text("")
                self.invoke("recover", success=False)
                self.assertEqual(self.installed_files(), snapshot)
                self.assertEqual(self.journal.read_text(), content)
                self.assertEqual((self.home / "actions").read_text(), "")
        self.journal.write_text(json.dumps(valid))
        self.invoke("recover")

    def test_symlinked_backup_is_never_followed(self):
        self.invoke()
        self.crash("reserved-app")
        journal = json.loads(self.journal.read_text())
        store = self.app.parent / f".button-buddy-{journal['id']}-app"
        original = store.with_name("kept-original")
        store.rename(original)
        outside = self.home / "outside"
        outside.mkdir()
        note = outside / "keep-me"
        note.write_text("unrelated")
        store.symlink_to(outside, target_is_directory=True)
        self.invoke("recover", success=False)
        self.assertEqual(note.read_text(), "unrelated")
        self.assertTrue(store.is_symlink())
        self.assertTrue(self.journal.exists())
        store.unlink()
        original.rename(store)
        self.invoke("recover")

    def test_journal_and_lock_must_be_private_regular_files(self):
        self.invoke()
        self.crash("reserved-app")
        self.journal.chmod(0o644)
        self.invoke("recover", success=False)
        self.assertEqual(self.journal.stat().st_mode & 0o777, 0o644)
        self.journal.chmod(0o600)
        original = self.journal.with_name("kept-journal")
        self.journal.rename(original)
        self.journal.symlink_to(original)
        self.invoke("recover", success=False)
        self.assertTrue(self.journal.is_symlink())
        self.journal.unlink()
        original.rename(self.journal)
        self.invoke("recover")
        lock = self.log.with_name("install.lock")
        lock.unlink()
        lock.symlink_to(self.config)
        settings = self.config.read_bytes()
        self.invoke(success=False)
        self.assertEqual(self.config.read_bytes(), settings)

    def test_binary_install_does_not_rewrite_saved_login_preferences(self):
        self.invoke()
        profile = self.config.with_name("startup.json")
        contents = '{"version": 99, "future-setting": "keep exactly"}\n'
        profile.write_text(contents)
        # The old installer used the CLI enable command, which tracks and writes
        # saved preferences. Activation now only changes the listener state.
        self.program(self.checkout / "bin/8bitdo-linux", """
            if [ "$1" = enable ]; then
              echo changed > "$XDG_CONFIG_HOME/resume-display/startup.json"
              exit 9
            fi
        """)
        self.invoke()
        self.assertEqual(profile.read_text(), contents)
        self.crash("service-restart")
        self.invoke("recover")
        self.assertEqual(profile.read_text(), contents)

    def test_journal_and_backup_flush_failures_restore_the_previous_install(self):
        self.invoke()
        original = self.installed_files()
        (self.checkout / "VERSION").write_text("next-build\n")
        for event in ("fail-journal-sync", "fail-backup-sync"):
            with self.subTest(event=event):
                result = self.crash(event, expected=1)
                self.assertIn("Simulated full filesystem", result.stderr)
                self.assert_recovered(original)

    def test_actual_staged_cli_rejects_future_settings_without_replacing_files(self):
        for name in ("bin/8bitdo-linux", "packaging/install-python.sh"):
            shutil.copy(ROOT / name, self.checkout / name)
        self.invoke()
        self.config.write_text("# preserve newer values\nUNKNOWN_FUTURE_SETTING=1\n")
        original = self.installed_files()
        result = self.invoke(success=False)
        self.assertIn("UNKNOWN_FUTURE_SETTING", result.stderr)
        self.assert_recovered(original)

    def test_recover_shell_option_needs_no_dependency_setup_or_valid_config(self):
        self.invoke()
        self.crash("reserved-app")
        self.config.write_text("UNKNOWN_FUTURE_SETTING=1\n")
        self.program(self.checkout / "bin/dependencies", "exit 9")
        result = subprocess.run(["bash", "install.sh", "--recover"], cwd=self.checkout,
                                env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.config.read_text(), "UNKNOWN_FUTURE_SETTING=1\n")
        self.assertFalse(self.journal.exists())

    def test_build_commit_is_optional_and_validated_before_replacement(self):
        self.invoke()
        self.assertFalse((self.app / "BUILD_COMMIT").exists())
        source = self.checkout / "BUILD_COMMIT"
        source.write_text("a" * 40 + "\n")
        self.invoke()
        self.assertEqual((self.app / "BUILD_COMMIT").read_text(), source.read_text())
        installed = self.installed_files()
        source.write_text("not-a-commit\n")
        self.invoke(success=False)
        self.assert_recovered(installed)
