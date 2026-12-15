"""Exercise the pre-Python installer in a private filesystem with fake package tools."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "bin/dependencies"


class DependencyScriptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bin = self.root / "usr/bin"
        self.bin.mkdir(parents=True)
        self.shadow = self.root / "shadow"
        self.shadow.mkdir()
        self.release = self.root / "etc/os-release"
        self.release.parent.mkdir()
        self.release.write_text('ID=cachyos\nID_LIKE="arch"\n')
        self.log = self.root / "transactions"
        self.script = self.root / "dependencies"
        # Redirect even the trusted system paths in a private *copy*. The
        # inherited PATH below also contains no real package or privilege tools.
        original = SCRIPT.read_text()
        self.assertIn("PATH=/usr/sbin:/usr/bin:/sbin:/bin", original)
        source = re.sub(r"(?<!\w)/(?:usr|s?bin|etc|run|lib|var)\b",
                        lambda match: str(self.root) + match[0], original)
        self.script.write_text(source)
        for name in ("cat", "sed", "grep", "readlink"):
            self.path(name).symlink_to(shutil.which(name))
        for name in ("install mkdir ln rm chmod dd env systemctl systemd-run loginctl "
                     "busctl gdbus modprobe udevadm python3 xdg-open").split():
            self.tool(name, "exit 0")
        self.tool("uname", "echo Linux")
        for name in ("pacman", "dnf", "apt-get", "sudo", "pkexec"):
            self.tool(name, 'echo unsafe >> "$LOG"; exit 84', shadow=True)
        for name in ("sudo", "pkexec"):
            self.tool(name, '''
                while [ "$#" -gt 0 ] && [ "${1#-}" != "$1" ]; do shift; done
                case "$1" in
                    "$TOOLS/pacman"|"$TOOLS/apt-get"|"$TOOLS/dnf") exec "$@" ;;
                    *) echo unsafe >> "$LOG"; exit 85 ;;
                esac
            ''')

    def path(self, name):
        return self.bin / name

    def tool(self, name, body, shadow=False):
        path = (self.shadow if shadow else self.bin) / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o755)

    def manager(self, name, result="success"):
        action = {"success": 'echo installed > "$TOOLS/kscreen-doctor"; /bin/chmod +x "$TOOLS/kscreen-doctor"',
                  "failure": "exit 42", "incomplete": "exit 0"}[result]
        self.tool(name, 'echo "${0##*/} $*" >> "$LOG"\n' + action)

    def invoke(self, *args, **env):
        return subprocess.run(["/bin/bash", str(self.script), *args], cwd=self.root,
                              env={"PATH": f"{self.shadow}:{self.bin}", "HOME": str(self.root),
                                   "LOG": str(self.log), "TOOLS": str(self.bin), **env},
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=8, text=True)

    def test_preview_then_one_transaction_and_idempotent_recheck(self):
        self.manager("pacman")
        args = ("--features", "display")
        plan = self.invoke(*args)
        self.assertNotEqual(plan.returncode, 0, plan.stdout)
        self.assertIn("libkscreen", plan.stdout)
        self.assertFalse(self.log.exists())
        for _ in range(2):
            result = self.invoke(*args, "--apply", "--yes")
            self.assertEqual(result.returncode, 0, result.stdout)
        calls = self.log.read_text().splitlines()
        self.assertEqual(len(calls), 1, calls)
        self.assertEqual(calls[0].split()[0], "pacman")
        self.assertEqual(calls[0].split().count("libkscreen"), 1)
        self.assertNotIn("-Sy", calls[0])
        self.assertNotIn("steam", calls[0])

    def test_missing_packages_are_grouped_by_distribution(self):
        self.path("gdbus").unlink()
        self.tool("python3", 'case "$*" in *tkinter*) exit 1;; esac')
        for distro, manager, package, toolkit in (("cachyos", "pacman", "glib2", "tk"),
                                                  ("debian", "apt-get", "libglib2.0-bin", "python3-tk"),
                                                  ("ubuntu", "apt-get", "libglib2.0-bin", "python3-tk"),
                                                  ("fedora", "dnf", "glib2", "python3-tkinter")):
            with self.subTest(distro=distro):
                self.release.write_text(f'ID="{distro}"\n')
                self.manager(manager)
                result = self.invoke("--features", "native-gui,bluetooth", "--check")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(package, result.stdout)
                self.assertIn(toolkit, result.stdout)
                self.assertIn("bluez", result.stdout)
                self.assertFalse(self.log.exists())

    def test_browser_gui_needs_only_opener_and_native_fallback_requests_tk(self):
        self.tool("python3", 'case "$*" in *tkinter*) exit 1;; esac')
        self.manager("pacman")
        browser = self.invoke("--features", "gui", "--report")
        self.assertEqual(browser.returncode, 0, browser.stdout)
        self.assertNotIn("Python Tk", browser.stdout)
        self.path("xdg-open").unlink()
        browser = self.invoke("--features", "gui", "--report")
        self.assertEqual(browser.stdout.splitlines()[0].split("\t"), ["0", "1", "xdg-utils"])
        native = self.invoke("--features", "native-gui", "--report")
        self.assertEqual(native.stdout.splitlines()[0].split("\t"), ["0", "1", "tk"])
        self.assertFalse(self.log.exists())

    def test_pro3_evdev_is_opt_in_and_uses_distribution_package(self):
        self.tool("python3", 'case "$*" in *evdev*) exit 1;; esac')
        for distro, manager, package in (("cachyos", "pacman", "python-evdev"),
                                         ("debian", "apt-get", "python3-evdev"),
                                         ("ubuntu", "apt-get", "python3-evdev"),
                                         ("fedora", "dnf", "python3-evdev")):
            with self.subTest(distro=distro):
                self.release.write_text(f"ID={distro}\n")
                self.manager(manager)
                self.assertNotIn("evdev", self.invoke("--report", XDG_CURRENT_DESKTOP="KDE").stdout)
                plan = self.invoke("--features", "usb,pro3", "--report")
                self.assertEqual(plan.returncode, 1, plan.stdout)
                self.assertEqual(plan.stdout.splitlines()[0].split("\t"), ["0", "1", package])
                self.assertIn("Missing: Python evdev", plan.stdout)
                self.assertFalse(self.log.exists())

    def test_pro3_install_rechecks_evdev_and_respects_review(self):
        self.tool("python3", 'case "$*" in *evdev*) test -f "$HOME/evdev";; esac')
        self.tool("pacman", 'echo "$*" >> "$LOG"; : > "$HOME/evdev"')
        args = ("--features", "pro3", "--apply", "--yes", "--approved")
        stale = self.invoke(*args, "some-other-package")
        self.assertIn("package list changed", stale.stdout)
        self.assertFalse(self.log.exists())
        for _ in range(2):
            installed = self.invoke(*args, "python-evdev")
            self.assertEqual(installed.returncode, 0, installed.stdout)
        self.assertEqual(self.log.read_text().splitlines(), ["-S --needed --noconfirm python-evdev"])

    @unittest.skipIf(os.geteuid() == 0, "Root bypasses graphical authorization")
    def test_reviewed_install_reports_desktop_authorization_errors(self):
        self.tool("python3", 'case "$*" in *evdev*) exit 1;; esac')
        self.manager("pacman")
        self.tool("pkexec", '''
            test "$1" = --disable-internal-agent && test "$2" = "$TOOLS/pacman" || exit 99
            exit "$APPROVAL"
        ''')
        for code, reason in (("126", "approval was cancelled"), ("127", "authentication prompt")):
            with self.subTest(code=code):
                result = self.invoke("--features", "pro3", "--apply", "--yes", "--approved",
                                     "python-evdev", APPROVAL=code)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stdout)
                self.assertFalse(self.log.exists())

    def test_automatic_kde_plan_deduplicates_shared_packages(self):
        self.manager("pacman")
        for program in ("systemctl", "busctl", "loginctl", "udevadm"):
            self.path(program).unlink()
        report = self.invoke("--report", XDG_CURRENT_DESKTOP="KDE")
        ready, authorized, packages = report.stdout.splitlines()[0].split("\t")
        self.assertEqual((ready, authorized), ("0", "1"))
        self.assertCountEqual(packages.split(), ["systemd", "bluez", "bluez-utils", "libkscreen"])
        self.assertFalse(self.log.exists())

    def test_usb_requires_distribution_pkexec_without_authorizing_a_check(self):
        self.path("pkexec").unlink()
        for distro, manager, package in (("cachyos", "pacman", "polkit"),
                                         ("arch", "pacman", "polkit"),
                                         ("debian", "apt-get", "pkexec"),
                                         ("ubuntu", "apt-get", "pkexec"),
                                         ("fedora", "dnf", "polkit")):
            with self.subTest(distro=distro):
                self.release.write_text(f"ID={distro}\n")
                self.manager(manager)
                result = self.invoke("--features", "usb", "--report")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertEqual(result.stdout.splitlines()[0].split("\t"), ["0", "0", package])
                self.assertIn("Missing: pkexec", result.stdout)
                self.assertIn("Graphical authorization is unavailable", result.stdout)
                self.assertFalse(self.log.exists())
        minimal = self.invoke("--minimal", "--report")
        self.assertEqual(minimal.returncode, 0, minimal.stdout)

    @unittest.skipIf(os.geteuid() == 0, "Root deliberately ignores the user Python path")
    def test_usb_checks_system_python_even_when_application_python_works(self):
        self.tool("python3", "exit 1")
        self.tool("python3", "exit 0", shadow=True)
        self.manager("pacman")
        result = self.invoke("--features", "usb", "--report")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout.splitlines()[0].split("\t"), ["0", "1", "python"])
        self.assertIn("System Python 3.9+", result.stdout)
        self.assertFalse(self.log.exists())

    def test_apt_uses_available_kde_package(self):
        self.release.write_text("ID=ubuntu\n")
        self.manager("apt-get")
        self.tool("apt-cache", 'if [ "$2" = libkf5screen-bin ]; then echo "Candidate: 5.27"; fi')
        response = self.invoke("--features", "display")
        self.assertIn("libkf5screen-bin", response.stdout)
        self.tool("apt-cache", 'echo "Candidate: 6.1"')
        response = self.invoke("--features", "display")
        self.assertIn("libkscreen-bin", response.stdout)
        self.assertFalse(self.log.exists())

    def test_apt_and_dnf_install_selected_features_only(self):
        for distro, manager, package in (("ubuntu", "apt-get", "libkscreen-bin"),
                                         ("fedora", "dnf", "libkscreen")):
            with self.subTest(distro=distro):
                self.release.write_text(f"ID={distro}\n")
                self.manager(manager)
                self.tool("apt-cache", 'echo "Candidate: 6.1"')
                response = self.invoke("--features", "display", "--apply", "--yes")
                self.assertEqual(response.returncode, 0, response.stdout)
                calls = self.log.read_text().splitlines()
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0].split()[0], manager)
                self.assertIn(package, calls[0].split())
                self.assertNotIn("bluez", calls[0])
                self.path("kscreen-doctor").unlink()
                self.log.unlink()

    def test_native_steam_prevents_flatpak_install(self):
        self.manager("pacman")
        self.tool("steam", 'echo unexpected-launch >> "$LOG"')
        self.tool("flatpak", 'echo unexpected-flatpak >> "$LOG"; exit 1')
        response = self.invoke("--minimal", "--with-steam", "--apply", "--yes")
        self.assertEqual(response.returncode, 0, response.stdout)
        self.assertFalse(self.log.exists())

    @unittest.skipIf(os.geteuid() == 0, "Steam installation requires a regular account")
    def test_only_explicit_request_installs_steam_and_once(self):
        self.tool("flatpak", '''
            case "$1" in
                info) test -f "$HOME/steam-installed" ;;
                install) echo "$*" >> "$LOG"; : > "$HOME/steam-installed" ;;
                *) exit 50 ;;
            esac
        ''')
        args = ("--minimal", "--apply", "--yes")
        self.assertEqual(self.invoke(*args).returncode, 0)
        self.assertFalse(self.log.exists())
        for _ in range(2):
            result = self.invoke(*args, "--with-steam")
            self.assertEqual(result.returncode, 0, result.stdout)
        calls = self.log.read_text().splitlines()
        self.assertEqual(len(calls), 1)
        self.assertIn("--user", calls[0])
        self.assertIn("com.valvesoftware.Steam.flatpakref", calls[0])

    def test_rejects_unknown_packages_and_stale_confirmation(self):
        self.manager("pacman")
        for args in (("--features", "display,other"),
                     ("--features", "display", "--approved", "some-other-package")):
            response = self.invoke(*args, "--apply", "--yes")
            self.assertNotEqual(response.returncode, 0, response.stdout)
            self.assertFalse(self.log.exists())

    def test_failed_or_incomplete_transaction_never_reports_success(self):
        for outcome in ("failure", "incomplete"):
            with self.subTest(outcome=outcome):
                self.manager("pacman", outcome)
                response = self.invoke("--features", "display", "--apply", "--yes")
                self.assertNotEqual(response.returncode, 0, response.stdout)
                self.assertIn("pacman", self.log.read_text())
                self.log.unlink()

    def test_unsupported_and_immutable_hosts_never_install(self):
        self.manager("dnf")
        self.manager("pacman")
        for distro in ("unknown", "fedora"):
            with self.subTest(distro=distro):
                self.release.write_text(f"ID={distro}\n")
                if distro == "fedora":
                    (self.root / "run").mkdir()
                    (self.root / "run/ostree-booted").touch()
                result = self.invoke("--features", "display", "--apply", "--yes")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertFalse(self.log.exists())

    def test_apt_refreshes_once_if_only_later_package_lacks_candidate(self):
        self.release.write_text("ID=ubuntu\n")
        self.path("gdbus").unlink()
        self.tool("apt-cache", '''
            case "$2" in
                libglib2.0-bin) echo "Candidate: 2.0" ;;
                libkf5screen-bin) test -f "$HOME/updated" && echo "Candidate: 5.27" ;;
            esac
        ''')
        self.tool("apt-get", '''
            echo "$*" >> "$LOG"
            if [ "$1" = update ]; then : > "$HOME/updated"; exit 0; fi
            for program in gdbus kscreen-doctor; do
                echo installed > "$TOOLS/$program"
                /bin/chmod +x "$TOOLS/$program"
            done
        ''')
        result = self.invoke("--features", "display", "--apply", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.log.read_text().splitlines(), [
            "update", "--no-remove install -y libglib2.0-bin libkf5screen-bin"])

    def test_no_privileged_call_if_no_interactive_approval(self):
        self.manager("pacman")
        plan = self.invoke("--apply", "--features", "display")
        self.assertNotEqual(plan.returncode, 0)
        self.assertIn("terminal", plan.stdout)
        self.assertFalse(self.log.exists())
