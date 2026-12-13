"""Exercise optional Decky detection without contacting Steam or changing services."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import decky, systemd


class DeckyDetectionTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.root = self.home / "homebrew"
        stack.enter_context(patch.object(decky.Path, "home", return_value=self.home))
        self.system = {"LoadState": "not-found"}
        self.user = {"LoadState": "not-found"}
        self.run = stack.enter_context(patch.object(systemd.subprocess, "run", side_effect=self.invoke))

    def invoke(self, args, **options):
        self.assertEqual(args[0], "systemctl")
        self.assertIn("show", args)
        self.assertIn("--no-pager", args)
        self.assertIn("plugin_loader.service", args)
        self.assertEqual(options["stdin"], subprocess.DEVNULL)
        self.assertEqual(options["stderr"], subprocess.DEVNULL)
        self.assertLessEqual(options["timeout"], 3)
        self.assertNotIn("shell", options)
        data = self.user if "--user" in args else self.system
        if isinstance(data, Exception):
            raise data
        output = "\n".join(key + "=" + value for key, value in data.items())
        return subprocess.CompletedProcess(args, 0, output, "PrivateDesktop")

    def unit(self, state="active", root=None, **extra):
        data = {"LoadState": "loaded", "ActiveState": state,
                "SubState": "running" if state == "active" else "dead",
                "Environment": '"PRIVILEGED_PATH=' + str(root or self.root) + '"'}
        data.update(extra)
        return data

    def plugin(self, root=None, directory="ButtonBuddy", version="0.1.0"):
        path = (root or self.root) / "plugins" / directory
        (path / "dist").mkdir(parents=True)
        (path / "plugin.json").write_text(json.dumps({"name": "Button Buddy", "api_version": 1}))
        (path / "package.json").write_text(json.dumps({"name": "button-buddy-decky", "version": version}))
        (path / "main.py").write_text("raise AssertionError('detection must never execute plugins')\n")
        (path / "dist/index.js").write_text("throw new Error('detection must never execute plugins');\n")
        return path

    def binary(self, root=None):
        path = (root or self.root) / "services/PluginLoader"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Never execute this file.\n")
        path.chmod(0o755)
        return path

    def test_missing_is_optional_and_checks_both_service_managers(self):
        data = decky.report()
        self.assertEqual(data, {"loader": "missing", "plugin": "missing", "plugin_version": None})
        self.assertEqual(self.run.call_count, 2)
        self.assertIn("Decky is optional", decky.describe(data))
        self.assertIn("Install Decky", decky.describe(data))

    def test_plain_text_report_has_optional_heading_and_copyable_fixed_guides(self):
        text = decky.describe({"loader": "PrivateDesktop", "plugin": "PrivateDesktop",
                               "plugin_version": "0.1.0-PrivateDesktop"})
        self.assertTrue(text.startswith("Optional: Steam Big Picture / Decky\n"))
        self.assertIn(decky.DECKY_GUIDE_URL, text)
        self.assertIn(decky.PLUGIN_GUIDE_URL, text)
        self.assertNotIn("PrivateDesktop", text)

    def test_running_system_service_with_custom_quoted_privileged_path(self):
        custom = self.home / "PrivateDesktop custom root"
        self.plugin(root=custom)
        self.system = self.unit(root=custom)
        self.system["Environment"] += ' "UNPRIVILEGED_PATH=/unrelated"'
        data = decky.report()
        self.assertEqual(data, {"loader": "running", "plugin": "installed", "plugin_version": "0.1.0"})
        self.assertNotIn("PrivateDesktop", json.dumps(data) + decky.describe(data))
        self.assertNotIn(str(self.home), json.dumps(data) + decky.describe(data))
        self.assertIn("Confirm the Decky tab", decky.describe(data))

    def test_legacy_running_user_service_wins_over_stopped_system_copy(self):
        custom = self.home / "legacy"
        self.plugin(root=custom, directory="renamed-plugin")
        self.system = self.unit("inactive")
        self.user = self.unit(root=custom)
        self.assertEqual(decky.report()["plugin"], "installed")
        self.assertEqual(decky.report()["loader"], "running")

    def test_rechecking_observes_service_and_plugin_changes(self):
        self.system = self.unit("inactive")
        self.assertEqual(decky.report()["loader"], "inactive")
        self.assertEqual(decky.report()["plugin"], "missing")
        self.plugin()
        self.system = self.unit()
        self.assertEqual(decky.report()["loader"], "running")
        self.assertEqual(decky.report()["plugin"], "installed")

    def test_failed_and_masked_services_need_attention(self):
        for fields, expected in (({"ActiveState": "failed"}, "failed"),
                                 ({"LoadState": "masked", "ActiveState": "inactive"}, "inactive"),
                                 ({"LoadState": "bad-setting"}, "failed"),
                                 ({"LoadState": "error"}, "failed"),
                                 ({"ActiveState": "activating"}, "unknown"),
                                 ({"SubState": "exited"}, "unknown")):
            with self.subTest(fields=fields):
                self.system = self.unit(**fields)
                self.assertEqual(decky.report()["loader"], expected)

    def test_two_active_copies_are_ambiguous(self):
        self.system = self.unit()
        self.user = self.unit(root=self.home / "other")
        self.assertEqual(decky.report(), {"loader": "unknown", "plugin": "unknown", "plugin_version": None})

    def test_unavailable_system_manager_is_not_reported_as_absence(self):
        self.system = subprocess.TimeoutExpired("PrivateDesktop", 3)
        self.plugin()
        self.assertEqual(decky.report(), {"loader": "unknown", "plugin": "unknown", "plugin_version": None})

    def test_running_service_remains_detected_without_user_bus(self):
        self.system = self.unit()
        self.user = FileNotFoundError("PrivateDesktop")
        self.plugin()
        self.assertEqual(decky.report()["loader"], "running")
        self.assertEqual(decky.report()["plugin"], "installed")

    def test_stopped_copy_and_unknown_other_manager_remain_uncertain(self):
        self.system = self.unit("inactive")
        self.user = PermissionError("PrivateDesktop")
        self.assertEqual(decky.report()["loader"], "unknown")

    def test_nonzero_bus_error_and_invalid_output_remain_unknown(self):
        for code, output in ((1, "Failed to connect: PrivateDesktop"),
                             (1, "LoadState=loaded\nActiveState=active"),
                             (0, "ActiveState=inactive"), (0, "x" * (decky.MAX_METADATA + 1))):
            with self.subTest(code=code, output_length=len(output)):
                self.run.side_effect = None
                self.run.return_value = subprocess.CompletedProcess([], code, output, "PrivateDesktop")
                data = decky.report()
                self.assertEqual(data["loader"], "unknown")
                self.assertNotIn("PrivateDesktop", decky.describe(data))

    def test_missing_load_state_is_recognized_with_systemctl_not_found_exit(self):
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 4, "LoadState=not-found", "")
        self.assertEqual(decky.report()["loader"], "missing")

    def test_retained_plugins_after_uninstall_do_not_imply_loader_installed(self):
        self.plugin()
        (self.root / ".loader.version").write_text("v3.2.1")
        self.assertEqual(decky.report(), {"loader": "missing", "plugin": "installed", "plugin_version": "0.1.0"})

    def test_binary_without_unit_requires_attention(self):
        self.binary()
        self.assertEqual(decky.report()["loader"], "inactive")
        (self.root / "services/PluginLoader").chmod(0o644)
        self.assertEqual(decky.report()["loader"], "missing")

    def test_unknown_home_does_not_crash_or_guess_another_account(self):
        with patch.object(decky.Path, "home", side_effect=RuntimeError("PrivateDesktop")):
            self.assertEqual(decky.report(), {"loader": "unknown", "plugin": "unknown", "plugin_version": None})

    def test_custom_root_does_not_fall_back_to_stale_default_plugin(self):
        self.plugin()
        self.system = self.unit(root=self.home / "different")
        self.assertEqual(decky.report()["plugin"], "missing")

    def test_runtime_path_fallbacks_match_upstream(self):
        self.plugin()
        for environment in ('"UNPRIVILEGED_PATH=' + str(self.root) + '"',
                            '"PLUGIN_PATH=' + str(self.root / "plugins") + '"'):
            with self.subTest(environment=environment):
                self.system = self.unit(Environment=environment)
                self.assertEqual(decky.report()["plugin"], "installed")

    def test_recognize_standard_frozen_executable_without_runtime_overrides(self):
        self.plugin()
        executable = self.binary()
        self.system = self.unit(Environment="", ExecStart="{ path=" + str(executable) + " ; argv[]=" + str(executable) + " ; }")
        self.assertEqual(decky.report()["plugin"], "installed")
        self.system["ExecStart"] = "{ path=/usr/bin/python3 ; argv[]=python3 custom-loader.py ; }"
        self.system["WorkingDirectory"] = str(self.root / "services")
        self.assertEqual(decky.report()["plugin"], "unknown")

    def test_unsupported_service_overrides_never_guess_a_plugin_root(self):
        self.plugin()
        for key in ("EnvironmentFiles", "UnsetEnvironment", "PassEnvironment", "RootDirectory", "RootImage"):
            with self.subTest(key=key):
                self.system = self.unit(**{key: "PrivateDesktop"})
                data = decky.report()
                self.assertEqual(data["loader"], "running")
                self.assertEqual(data["plugin"], "unknown")
        for environment in ('PRIVILEGED_PATH=relative', 'PRIVILEGED_PATH=%h/homebrew',
                            'PRIVILEGED_PATH=$HOME/homebrew', '"PRIVILEGED_PATH=unterminated',
                            r'PRIVILEGED_PATH=/home/private\x20name/homebrew'):
            with self.subTest(environment=environment):
                self.system = self.unit(Environment=environment)
                self.assertEqual(decky.report()["plugin"], "unknown")

    def test_inherited_plugin_environment_is_not_used_as_loader_configuration(self):
        self.system = self.unit(Environment="", WorkingDirectory="")
        with patch.dict(os.environ, {"DECKY_PLUGIN_DIR": str(self.plugin()),
                                     "HOMEBREW_FOLDER": str(self.root), "PRIVILEGED_PATH": str(self.root)}):
            self.assertEqual(decky.report()["plugin"], "unknown")

    def test_missing_runtime_files_report_incomplete(self):
        path = self.plugin()
        self.system = self.unit()
        (path / "dist/index.js").unlink()
        self.assertEqual(decky.report()["plugin"], "incomplete")
        self.assertIn("Reinstall", decky.describe(decky.report()))

    def test_malformed_manifest_is_incomplete_without_exposing_content(self):
        path = self.plugin()
        self.system = self.unit()
        for content in ("PrivateDesktop", "[]", "x" * (decky.MAX_METADATA + 1)):
            with self.subTest(size=len(content)):
                (path / "plugin.json").write_text(content)
                data = decky.report()
                self.assertEqual(data["plugin"], "incomplete")
                self.assertNotIn("PrivateDesktop", decky.describe(data))

    def test_metadata_permission_denied_is_unknown_not_missing(self):
        path = self.plugin()
        self.system = self.unit()
        original = decky.os.open

        def read(filename, flags, *args, **kwargs):
            if filename == path / "plugin.json":
                raise PermissionError("PrivateDesktop")
            return original(filename, flags, *args, **kwargs)

        with patch.object(decky.os, "open", side_effect=read):
            self.assertEqual(decky.report()["plugin"], "unknown")

    def test_unreadable_plugin_directory_is_unknown(self):
        self.system = self.unit()
        with patch.object(decky.os, "scandir", side_effect=PermissionError("PrivateDesktop")):
            self.assertEqual(decky.report()["plugin"], "unknown")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires a FIFO")
    def test_metadata_fifo_does_not_block_the_checker(self):
        path = self.plugin()
        self.system = self.unit()
        (path / "plugin.json").unlink()
        os.mkfifo(path / "plugin.json")
        self.assertEqual(decky.report()["plugin"], "incomplete")

    def test_unrelated_plugin_does_not_count_as_button_buddy(self):
        path = self.plugin(directory="OtherPlugin")
        self.system = self.unit()
        (path / "plugin.json").write_text('{"name":"Other Plugin"}')
        (path / "package.json").write_text('{"name":"other-plugin","version":"1.0.0"}')
        self.assertEqual(decky.report()["plugin"], "missing")

    def test_duplicate_installations_are_not_presented_as_ready(self):
        self.system = self.unit()
        self.plugin()
        self.plugin(directory="other-copy", version="0.2.0")
        self.assertEqual(decky.report()["plugin"], "unknown")

    def test_directory_scan_is_bounded_and_does_not_claim_missing_when_truncated(self):
        self.system = self.unit()
        (self.root / "plugins/first").mkdir(parents=True)
        self.plugin()
        with patch.object(decky, "MAX_PLUGINS", 1):
            self.assertEqual(decky.report()["plugin"], "unknown")

    def test_arbitrary_version_metadata_is_never_copied_to_public_diagnostics(self):
        self.system = self.unit()
        for value in ("0.1.0-PrivateDesktop", "PrivateDesktop", {"private": "PrivateDesktop"}):
            with self.subTest(version=value):
                path = self.root / "plugins/ButtonBuddy/package.json"
                if not path.exists():
                    self.plugin(version=value)
                else:
                    path.write_text(json.dumps({"name": "button-buddy-decky", "version": value}))
                data = decky.report()
                self.assertEqual(data["plugin"], "installed")
                self.assertIsNone(data["plugin_version"])
                self.assertNotIn("PrivateDesktop", json.dumps(data) + decky.describe(data))


if __name__ == "__main__":
    unittest.main()
