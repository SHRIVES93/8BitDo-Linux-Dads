"""Optional Decky diagnostics must never change the native dependency plan."""
from contextlib import redirect_stdout
from io import StringIO
import subprocess
import unittest
from unittest.mock import patch

from src.button_buddy import cli, dependencies


class OptionalDeckyTests(unittest.TestCase):
    def test_check_keeps_required_dependency_exit_status_for_all_optional_states(self):
        for code in (0, 1):
            for state in ("missing", "inactive", "failed", "unknown", "running"):
                with self.subTest(code=code, state=state), \
                        patch.object(dependencies.subprocess, "run", return_value=
                                     subprocess.CompletedProcess([], code)) as run, \
                        patch.object(dependencies.decky, "report", return_value={
                            "loader": state, "plugin": "missing", "plugin_version": None}) as probe, \
                        patch("sys.argv", ["button-buddy", "deps", "--check", "--with-decky"]), \
                        redirect_stdout(StringIO()) as output:
                    self.assertEqual(cli.main(), code)
                    self.assertEqual(run.call_args.args[0], [str(dependencies.HELPER), "--features", "auto"])
                    probe.assert_called_once_with()
                    self.assertIn("Optional", output.getvalue())

    def test_default_cli_does_not_probe_or_install_decky(self):
        with patch.object(dependencies.subprocess, "run", return_value=
                          subprocess.CompletedProcess([], 0)) as run, \
                patch.object(dependencies.decky, "report") as probe, \
                patch("sys.argv", ["button-buddy", "deps", "--check"]):
            self.assertEqual(cli.main(), 0)
            probe.assert_not_called()
            self.assertEqual(run.call_args.args[0], [str(dependencies.HELPER), "--features", "auto"])

    def test_apply_only_passes_native_package_options_to_the_helper(self):
        with patch.object(dependencies.os, "geteuid", return_value=1000), \
                patch.object(dependencies.subprocess, "run", return_value=
                             subprocess.CompletedProcess([], 0)) as run, \
                patch.object(dependencies.decky, "report", return_value={
                    "loader": "missing", "plugin": "missing", "plugin_version": None}), \
                patch("sys.argv", ["button-buddy", "deps", "--features", "gui", "--apply", "--with-decky"]), \
                redirect_stdout(StringIO()):
            self.assertEqual(cli.main(), 0)
            self.assertEqual(run.call_args.args[0], [str(dependencies.HELPER), "--features", "gui", "--apply"])
