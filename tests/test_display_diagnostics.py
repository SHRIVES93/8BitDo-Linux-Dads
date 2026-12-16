"""Opt-in HDMI inspection with synthetic sysfs attributes and journal output."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from src.button_buddy import cli, display, display_diagnostics as diagnostics


NOW = 1_800_000_000


def entry(sender, message, ago=1):
    return json.dumps({"SYSLOG_IDENTIFIER": sender, "MESSAGE": message,
                       "__REALTIME_TIMESTAMP": str((NOW - ago) * 1_000_000),
                       "_HOSTNAME": "private-host", "_BOOT_ID": "private-id"})


def journal(*rows, code=0, error=b""):
    return subprocess.CompletedProcess([], code, "\n".join(rows).encode(), error)


class DisplayDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        stack.enter_context(patch.object(diagnostics, "DRM", self.root))
        stack.enter_context(patch.object(diagnostics.time, "time", return_value=NOW))
        self.run = stack.enter_context(patch.object(diagnostics.subprocess, "run", return_value=journal()))

    def connector(self, name, status="connected", enabled="enabled", dpms="On"):
        path = self.root / name
        path.mkdir()
        for field, value in (("status", status), ("enabled", enabled), ("dpms", dpms)):
            if value:
                (path / field).write_text(value + "\n")

    def test_only_requested_cli_check_reads_fixed_bounded_journals(self):
        args = cli.parser().parse_args(["display", "diagnose"])
        self.run.assert_not_called()
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            cli.parser().parse_args(["display", "diagnose", "--apply"])
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(args.handler(args), 0)
        self.assertIn("Current boot", out.getvalue())
        self.assertEqual(self.run.call_count, 2)
        for call, mode in zip(self.run.call_args_list, ("--dmesg", "--user")):
            command, = call.args
            self.assertEqual(command[0], "journalctl")
            for value in (mode, "--boot=0", f"--since=@{NOW - 900}", "--no-pager",
                          "--output-fields=SYSLOG_IDENTIFIER,MESSAGE", "--lines=201"):
                self.assertIn(value, command)
            self.assertNotIn("--all", command)
            self.assertLessEqual(call.kwargs["timeout"], 3)
            self.assertIs(call.kwargs["stdin"], subprocess.DEVNULL)

    def test_only_known_hdmi_states_are_returned_and_missing_fields_are_visible(self):
        self.connector("card7-HDMI-A-5")
        self.connector("card7-HDMI-A-6", "disconnected", "disabled", "Off")
        self.connector("card7-HDMI-A-7", "private-value", enabled=None, dpms="Standby")
        self.connector("card7-DP-1")
        result = display.diagnose()
        self.assertEqual(result["drm"], {"status": "partial", "connectors": [
            {"status": "connected", "enabled": "enabled", "dpms": "on"},
            {"status": "disconnected", "enabled": "disabled", "dpms": "off"},
            {"status": "unavailable", "enabled": "unavailable", "dpms": "standby"},
        ]})
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("card7", json.dumps(result))
        self.assertIn("Check picture and sound separately", result["summary"])

    def test_timeline_uses_last_matching_event_and_does_not_echo_identifiers(self):
        kernel = journal(
            entry("kernel", "PM: suspend exit", 10),
            entry("kernel", "[drm:nv_drm_atomic_commit [nvidia_drm]] *ERROR* [GPU private] "
                            "Flip event timeout on head 0", 15),
            entry("kernel", "PM: suspend entry (deep)", 22),
            entry("kernel", "PM: suspend exit", 901),
            entry("kernel", "PM: suspend entry (deep)", -3),
            entry("kernel", "unrelated DRM Flip event timeout"),
        )
        failure = "spa.alsa: private-speaker: snd_pcm_start: Broken pipe"
        user = journal(
            entry("pipewire", failure, 11), entry("pipewire", failure, 17),
            entry("unrelated", failure), entry("pipewire", "other Broken pipe"),
            entry("8bitdo-linux", "All screens: DPMS off for 2 seconds, then on.", 5),
            entry("pudgypad", "Requested display power on for all screens.", 3),
        )
        self.run.side_effect = [kernel, user]
        result = display.diagnose()
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("snd_pcm_start", json.dumps(result))
        for source, expected in (("kernel", {"suspend": 22, "resume": 10, "nvidia_flip_timeout": 15}),
                                 ("user", {"alsa_broken_pipe": 11, "refresh": 5, "display_on": 3})):
            data = result["journal"][source]
            self.assertEqual(data["status"], "ok")
            for key, ago in expected.items():
                latest = time.strftime("%H:%M:%S", time.localtime(NOW - ago))
                self.assertEqual(data["events"][key], {"count": 2 if key == "alsa_broken_pipe" else 1,
                                                       "last": latest})
        summary = result["summary"]
        self.assertLess(summary.index("broken pipes"), summary.index("Suspend exits"))
        self.assertLess(summary.index("Suspend exits"), summary.index("refresh notices"))

    def test_missing_input_is_distinct_from_no_visible_matches(self):
        self.run.side_effect = [journal(code=1, error=b"private permission error"), journal(code=1)]
        result = display.diagnose()
        self.assertEqual(result["drm"]["status"], "none")
        self.assertEqual(result["journal"]["kernel"], {"status": "unavailable", "events": {}})
        self.assertIn("No matching user entries", result["summary"])
        self.assertNotIn("private", json.dumps(result))
        self.run.side_effect = [FileNotFoundError("private path"), subprocess.TimeoutExpired("private", 3)]
        with patch.object(diagnostics, "DRM", self.root / "missing"):
            result = display.diagnose()
        self.assertEqual(result["drm"]["status"], "unavailable")
        for data in result["journal"].values():
            self.assertEqual(data["status"], "unavailable")
        self.assertNotIn("private", json.dumps(result))

    def test_malformed_and_truncated_sources_are_marked_partial(self):
        self.run.side_effect = [
            journal("private", "{}", "null", entry("kernel", ["private"]), entry("kernel", "PM: suspend exit")),
            journal(*([entry("pipewire", "spa.alsa: private: Broken pipe")] * 201)),
        ]
        result = display.diagnose()
        self.assertNotIn("private", json.dumps(result))
        for data in result["journal"].values():
            self.assertEqual(data["status"], "partial")
        self.assertEqual(result["journal"]["kernel"]["events"]["resume"]["count"], 1)
        self.assertEqual(result["journal"]["user"]["events"]["alsa_broken_pipe"]["count"], 200)
