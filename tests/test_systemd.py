"""Keep missing services distinct from failed queries across all consumers."""
import subprocess
import unittest
from unittest.mock import patch

from src.button_buddy import session, systemd


class UnitProbeTests(unittest.TestCase):
    def test_scope_and_requested_properties_are_explicit(self):
        output = "LoadState=loaded\nActiveState=active\nEnvironment=PRIVATE=value\nPrivate=hidden\n"
        with patch.object(systemd.subprocess, "run", return_value=
                          subprocess.CompletedProcess([], 0, output)) as run:
            for user in (False, True):
                with self.subTest(user=user):
                    result = systemd.unit_state("example.service", user=user,
                                                properties=("ActiveState", "Environment"))
                    self.assertEqual(result, {"LoadState": "loaded", "ActiveState": "active",
                                              "Environment": "PRIVATE=value"})
                    args = run.call_args.args[0]
                    self.assertEqual("--user" in args, user)
                    self.assertIn("--property=LoadState,ActiveState,Environment", args)
                    self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
                    self.assertEqual(run.call_args.kwargs["stderr"], subprocess.DEVNULL)
                    self.assertEqual(run.call_args.kwargs["timeout"], 3)

    def test_missing_units_survive_known_systemctl_exit_codes(self):
        for code in (0, 1, 4):
            with self.subTest(code=code), patch.object(systemd.subprocess, "run", return_value=
                    subprocess.CompletedProcess([], code, "LoadState=not-found\nActiveState=inactive\n")):
                self.assertEqual(systemd.unit_state("missing.service"),
                                 {"LoadState": "not-found", "ActiveState": "inactive"})
                self.assertEqual(session.unit_state("missing.service")["LoadState"], "not-found")

    def test_failed_or_unreadable_queries_do_not_imply_missing_units(self):
        for code, output in ((1, ""), (1, "LoadState=loaded\nActiveState=active\n"),
                             (127, "LoadState=not-found\n"), (0, "unrecognized output"),
                             (0, "x" * (systemd.MAX_OUTPUT + 1))):
            with self.subTest(code=code, size=len(output)), patch.object(systemd.subprocess, "run", return_value=
                    subprocess.CompletedProcess([], code, output)):
                self.assertIsNone(systemd.unit_state("example.service"))
                self.assertEqual(session.unit_state("example.service"), {})
        for error in (FileNotFoundError(), PermissionError(), subprocess.TimeoutExpired("systemctl", 3)):
            with self.subTest(error=type(error).__name__), patch.object(systemd.subprocess, "run", side_effect=error):
                self.assertIsNone(systemd.unit_state("example.service"))


if __name__ == "__main__":
    unittest.main()
