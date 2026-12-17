"""Plasma registration behavior with isolated files and a simulated session bus."""
from contextlib import ExitStack, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import shortcut as sc, cli, steam


class ShortcutTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(sc.config, "CONFIG", self.home / "settings" / "config"))
        stack.enter_context(patch.dict(os.environ, HOME=str(self.home), WAYLAND_DISPLAY="wayland-0",
                                      XDG_DATA_HOME=str(self.home / "my data"),
                                      XDG_DATA_DIRS=str(self.home / "system")))
        stack.enter_context(patch("shutil.which", return_value="/usr/bin/kscreen-doctor"))
        self.tool = self.home / 'a path with 50% "quotes" $var' / "8bitdo-linux"
        self.tool.parent.mkdir()
        self.tool.touch(mode=0o755)
        stack.enter_context(patch.object(sc, "TOOL", self.tool))
        self.run = stack.enter_context(patch("subprocess.run", side_effect=self.bus))
        self.launcher = sc._path()
        self.keys = []
        self.busy = False
        self.other = False
        self.methods = []

    def bus(self, command, **kwargs):
        self.assertEqual(command[:2], ["busctl", "--user"])
        method, sig, *args = command[command.index("org.kde.KGlobalAccel") + 1:]
        self.methods.append(method)
        output = ""

        def result(t, value):
            return json.dumps({"type": t, "data": [value]})

        if method == "shortcutKeys":
            output = result("a(ai)", [[[n, 0, 0, 0]] for n in self.keys])
        elif method == "globalShortcutAvailable":
            self.assertEqual(sig, "(ai)s")
            output = result("b", not self.busy and int(args[1]) not in self.keys)
        elif method == "doRegister":
            self.assertTrue(self.launcher.is_file())
            self.assertEqual(args[2], "")
        elif method == "setForeignShortcutKeys":
            self.assertEqual(sig, "asa(ai)")
            self.assertEqual(args[:3], ["4", sc.COMPONENT, "_launch"])
            self.assertEqual(args[5:7], ["1", "4"])
            self.keys = [int(args[7])]
        elif method == "actionList":
            output = result("as", ["other" if self.other else sc.COMPONENT, "_launch", "TV", "TV"])
        elif method == "unregister":
            self.assertEqual(args[0], sc.COMPONENT)
            if args[1] == "_launch":
                self.keys = []
            output = result("b", True)
        else:
            self.fail(method)
        return subprocess.CompletedProcess(command, 0, output, "")

    def invoke(self, *args):
        with patch("sys.argv", ["8bitdo-linux", "shortcut", *args]), redirect_stdout(StringIO()):
            return cli.main()

    def test_preview_has_no_side_effects(self):
        self.assertEqual(self.invoke("install"), 0)
        self.assertEqual(self.methods, ["shortcutKeys", "globalShortcutAvailable"])
        self.assertFalse(self.launcher.parent.exists())

    def test_roundtrip_without_scripts_or_settings(self):
        self.assertEqual(self.invoke("install", "--apply"), 0)
        self.assertEqual(self.keys, [234881106])
        content = self.launcher.read_text()
        self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o700)
        self.assertIn("Name=PudgyPad – Refresh TV\n", content)
        self.assertIn('Exec="', content)
        self.assertIn('50%%', content)
        self.assertIn('" cec shortcut\n', content)
        self.assertNotIn("sh -c", content)
        self.assertEqual(sc.inspect()["state"], "installed")
        self.assertEqual(sc.install()["state"], "installed")
        self.assertEqual(self.methods.count("setForeignShortcutKeys"), 1)
        self.assertEqual(self.invoke("remove"), 0)
        self.assertTrue(self.launcher.is_file())
        self.assertEqual(self.invoke("remove", "--apply"), 0)
        self.assertEqual(self.keys, [])
        self.assertFalse(self.launcher.exists())
        self.assertFalse((self.home / ".config").exists())

    def test_button_buddy_launcher_remains_managed(self):
        self.assertEqual(self.invoke("install", "--apply"), 0)
        self.launcher.write_text(self.launcher.read_text().replace("PudgyPad", "Button Buddy ’95"))
        self.assertEqual(sc.inspect()["state"], "installed")
        self.assertEqual(self.invoke("remove", "--apply"), 0)

    def previous_launcher(self):
        # Keep the v0.9.0 format independent of the current template.
        self.launcher.parent.mkdir(parents=True)
        self.launcher.write_bytes((
            "[Desktop Entry]\nType=Application\nName=8BitDo Linux – Refresh TV\n"
            f"Exec={sc.desktop_arg(self.tool)} display refresh --apply\n"
            "Icon=8bitdo-linux\nStartupNotify=false\nX-KDE-GlobalAccel-CommandShortcut=true\n"
            "X-8BitDo-Linux-Shortcut=Ctrl+Alt+Shift+T\n"
        ).encode())
        self.keys = [0x0E000054]

    def test_upgrade_preserves_previous_shortcut_and_allows_removal(self):
        self.previous_launcher()
        original = self.launcher.read_bytes()
        self.assertEqual(sc.inspect()["state"], "installed")
        self.assertEqual(sc.install("Ctrl+Alt+Shift+T")["state"], "installed")
        self.assertEqual(self.launcher.read_bytes(), original)
        self.assertNotIn("setForeignShortcutKeys", self.methods)
        with self.assertRaises(ValueError):
            sc.install("Ctrl+Alt+Shift+R")
        self.assertEqual(sc.remove()["state"], "available")
        self.assertEqual(self.keys, [])
        self.assertFalse(self.launcher.exists())

    def test_cec_setup_only_updates_the_command_and_preserves_the_binding(self):
        self.assertFalse(sc.upgrade_manual())
        self.assertFalse(self.launcher.parent.exists())
        self.run.assert_not_called()
        self.previous_launcher()
        original = self.launcher.read_bytes()
        for title in (b"8BitDo Linux", "Button Buddy ’95".encode(), b"PudgyPad"):
            with self.subTest(title=title):
                old = original.replace(b"8BitDo Linux", title)
                self.launcher.write_bytes(old)
                self.assertTrue(sc.upgrade_manual())
                self.assertEqual(self.launcher.read_bytes(), old.replace(b"display refresh --apply", b"cec shortcut"))
                self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o700)
                self.assertFalse(sc.upgrade_manual())
                self.assertEqual(sc.inspect()["key"], "Ctrl+Alt+Shift+T")
        self.assertEqual(set(self.methods), {"shortcutKeys", "actionList"})
        self.assertEqual(sc.remove()["state"], "available")

    def test_cec_setup_leaves_conflicting_and_concurrently_edited_launchers_alone(self):
        self.previous_launcher()
        original = self.launcher.read_bytes()
        self.other = True
        with self.assertRaisesRegex(ValueError, "assignment"):
            sc.upgrade_manual()
        self.assertEqual(self.launcher.read_bytes(), original)

        def edit_during_check(key):
            self.launcher.write_text("user edit")
            return True

        with patch.object(sc, "_matches", side_effect=edit_during_check), self.assertRaises(ValueError):
            sc.upgrade_manual()
        self.assertEqual(self.launcher.read_text(), "user edit")
        self.assertEqual(list(self.launcher.parent.iterdir()), [self.launcher])

    def test_cec_upgrade_requires_wayland_and_keeps_original_on_write_failure(self):
        self.previous_launcher()
        original = self.launcher.read_bytes()
        with patch.dict(os.environ, WAYLAND_DISPLAY=""), self.assertRaisesRegex(ValueError, "Wayland"):
            sc.upgrade_manual()
        self.run.assert_not_called()
        with patch.object(os, "replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            sc.upgrade_manual()
        self.assertEqual(self.launcher.read_bytes(), original)
        self.assertEqual(list(self.launcher.parent.iterdir()), [self.launcher])

    def test_upgrade_rejects_edited_previous_shortcut(self):
        self.previous_launcher()
        edited = self.launcher.read_bytes().replace(b"display refresh --apply", b"display wake")
        self.launcher.write_bytes(edited)
        with self.assertRaises(ValueError):
            sc.upgrade_manual()
        self.assertEqual(sc.inspect()["state"], "changed")
        with self.assertRaises(ValueError):
            sc.remove()
        with self.assertRaises(ValueError):
            sc.install("Ctrl+Alt+Shift+T")
        self.assertEqual(self.launcher.read_bytes(), edited)
        self.run.assert_not_called()

    def test_existing_binding_and_script_left_alone(self):
        legacy = self.home / ".local/bin/refresh-tv.sh"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("#!/bin/sh\nexit 0\n")
        legacy.chmod(0o700)
        self.busy = True
        self.assertTrue(sc.inspect()["legacy"])
        self.assertEqual(sc.inspect()["state"], "conflict")
        with self.assertRaises(ValueError):
            sc.install()
        self.assertFalse(self.launcher.exists())
        self.assertEqual(legacy.read_text(), "#!/bin/sh\nexit 0\n")
        self.assertNotIn("setForeignShortcutKeys", self.methods)

    def test_alternate_key_and_changed_assignment(self):
        self.assertEqual(sc.install("Ctrl+Alt+Shift+T")["key"], "Ctrl+Alt+Shift+T")
        self.assertEqual(self.keys, [0x0E000054])
        with self.assertRaises(ValueError):
            sc.install()
        self.keys = [42]
        with self.assertRaises(ValueError):
            sc.remove()
        self.assertEqual(self.keys, [42])
        self.assertTrue(self.launcher.exists())

    def test_lost_race_rolls_back_only_new_action(self):
        self.other = True
        with self.assertRaises(RuntimeError):
            sc.install()
        self.assertFalse(self.launcher.exists())
        self.assertEqual(self.keys, [])

    def test_edited_or_symlink_launcher_never_overwritten(self):
        self.launcher.parent.mkdir(parents=True)
        self.launcher.write_text("custom data")
        with self.assertRaises(ValueError):
            sc.remove()
        with self.assertRaises(ValueError):
            sc.install()
        self.assertEqual(self.launcher.read_text(), "custom data")
        self.launcher.unlink()
        self.launcher.symlink_to(self.tool)
        with self.assertRaises(ValueError):
            sc.upgrade_manual()
        with self.assertRaises(ValueError):
            sc.install()
        self.assertTrue(self.launcher.is_symlink())
        self.run.assert_not_called()

    def test_malformed_or_unavailable_bus_blocks_changes(self):
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 0, "{}", "")
        with self.assertRaisesRegex(ValueError, "Unexpected Plasma"):
            sc.install()
        self.run.side_effect = FileNotFoundError
        self.assertEqual(sc.inspect()["state"], "blocked")
        self.assertFalse(self.launcher.exists())

    def test_invalid_key_or_no_wayland_rejected(self):
        with self.assertRaises(ValueError):
            sc.install("Ctrl+R\nExec=unsafe")
        del os.environ["WAYLAND_DISPLAY"]
        with self.assertRaisesRegex(ValueError, "Wayland"):
            sc.install()
        self.run.assert_not_called()

    def test_open_steam_targets_settings_only(self):
        self.run.side_effect = None
        with patch.object(sc.config, "load", return_value={"STEAM_CLIENT": "native"}), \
                patch.object(steam, "running_steam", return_value=None), \
                patch("shutil.which", return_value="/usr/bin/steam"):
            sc.open_steam()
        self.assertEqual(self.run.call_args.args[0][-2:], ["/usr/bin/steam", "steam://open/settings"])

    def test_community_layout_uses_the_fixed_steam_uri_after_plasma_registration(self):
        launches = []

        def run(command, **kwargs):
            if command[0] != "systemd-run":
                return self.bus(command, **kwargs)
            self.assertTrue(sc._matches(sc.DEFAULT_KEY))
            launches.append(command[command.index("--") + 1:])

        self.run.side_effect = run
        with patch.object(sc.config, "load", return_value={"STEAM_CLIENT": "flatpak"}), \
                patch.object(steam, "running_steam", return_value=None), \
                patch("shutil.which", return_value="/usr/bin/flatpak"), \
                patch.object(steam, "capture", return_value="app/com.valvesoftware.Steam/x86_64/stable"):
            result = sc.prepare(community_layout=True)
        self.assertEqual(launches, [["/usr/bin/flatpak", "run", "com.valvesoftware.Steam",
                                     "steam://controllerconfig/443510/3857532588"]])
        self.assertTrue(result["steam_requested"])
        self.assertIn("Apply Layout", result["message"])
        self.assertIn("tap X to test", result["message"])

    def test_community_layout_refuses_alternate_and_conflicting_keys_before_launch(self):
        with patch.object(sc, "open_steam") as opened:
            with self.assertRaisesRegex(ValueError, "requires"):
                sc.prepare("Ctrl+Alt+Shift+T", community_layout=True)
            self.run.assert_not_called()
            self.busy = True
            with self.assertRaises(ValueError):
                sc.prepare(community_layout=True)
        opened.assert_not_called()
        self.assertFalse(self.launcher.exists())

    def test_failed_layout_request_can_reuse_the_key_for_manual_setup(self):
        with patch.object(sc, "open_steam", side_effect=RuntimeError("Steam unavailable")) as opened:
            failed = sc.prepare(community_layout=True)
        opened.assert_called_once_with(community_layout=True)
        self.assertFalse(failed["steam_requested"])
        self.assertIn("manually", failed["message"])
        self.assertTrue(sc._matches(sc.DEFAULT_KEY))
        with patch.object(sc, "open_steam", return_value="Requested Steam settings.") as manual:
            retried = sc.prepare()
        manual.assert_called_once_with(community_layout=False)
        self.assertTrue(retried["steam_requested"])
        self.assertEqual(self.methods.count("setForeignShortcutKeys"), 1)

    def test_prepare_registers_the_selected_key_before_requesting_steam_settings(self):
        key = "Ctrl+Alt+Shift+T"

        def open_settings(*, community_layout):
            self.assertFalse(community_layout)
            self.assertTrue(sc._matches(key))
            self.assertEqual(self.launcher.read_bytes(), sc._entry(key))
            return "Requested Steam settings."

        with patch.object(sc, "open_steam", side_effect=open_settings) as opened:
            result = sc.prepare(key)
        self.assertEqual(result["state"], "installed")
        self.assertEqual(result["key"], key)
        self.assertTrue(result["steam_requested"])
        self.assertIn("save the layout", result["message"])
        self.assertIn("still needs to be tested", result["message"])
        opened.assert_called_once_with(community_layout=False)

    def test_prepare_conflict_and_registration_failure_do_not_open_steam(self):
        with patch.object(sc, "open_steam") as opened:
            self.busy = True
            with self.assertRaises(ValueError):
                sc.prepare()
            self.busy = False
            self.other = True
            with self.assertRaises(RuntimeError):
                sc.prepare()
        opened.assert_not_called()
        self.assertFalse(self.launcher.exists())
        self.assertEqual(self.keys, [])

    def test_prepare_keeps_a_registered_key_when_steam_fails_and_reuses_it_on_retry(self):
        key = "Ctrl+Alt+Shift+T"
        failure = subprocess.TimeoutExpired(["systemd-run"], 15)
        with patch.object(sc, "open_steam", side_effect=[failure, None]) as opened:
            first = sc.prepare(key)
            saved = self.launcher.read_bytes()
            self.assertEqual(first["state"], "installed")
            self.assertEqual(first["key"], key)
            self.assertFalse(first["steam_requested"])
            self.assertIn("timed out", first["message"])
            self.assertTrue(sc._matches(key))
            second = sc.prepare(key)
        self.assertTrue(second["steam_requested"])
        self.assertEqual(self.launcher.read_bytes(), saved)
        self.assertEqual(self.methods.count("setForeignShortcutKeys"), 1)
        self.assertEqual(opened.call_count, 2)

    def test_prepare_does_not_replace_an_existing_different_key(self):
        self.previous_launcher()
        original = self.launcher.read_bytes()
        with patch.object(sc, "open_steam") as opened:
            with self.assertRaises(ValueError):
                sc.prepare(sc.DEFAULT_KEY)
        opened.assert_not_called()
        self.assertEqual(self.launcher.read_bytes(), original)
        self.assertEqual(self.keys, [0x0E000054])
        self.assertNotIn("setForeignShortcutKeys", self.methods)

    def test_login_restores_only_missing_owned_shortcuts(self):
        key = "Ctrl+Alt+Shift+T"
        sc.install(key)
        self.launcher.unlink()
        sc.restore(key)
        self.assertEqual(self.launcher.read_bytes(), sc._entry(key))
        self.keys.clear()
        sc.restore(key)
        self.assertTrue(sc._matches(key))
        self.keys = [42]
        with self.assertRaises(ValueError):
            sc.restore(key)
        self.assertEqual(self.keys, [42])
        self.launcher.write_text("custom")
        with self.assertRaises(ValueError):
            sc.restore(key)
        self.assertEqual(self.launcher.read_text(), "custom")
