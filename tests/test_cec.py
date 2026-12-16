"""Exercise the user-facing CEC flow with no access to real serial or display devices."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import call, patch

from src.button_buddy import cec, cli, config, display, pro3, shortcut


ROUTE = {"card1-HDMI-A-1": "2.3.0.0"}
DEVICE = ("1-4.2", "/dev/ttyACM1")
SAVED = {"address": "2.3.0.0", "connector": "card1-HDMI-A-1", "port": "1-4.2"}


class CecTests(unittest.TestCase):
    def mock(self, *args, **kwargs):
        ctx = patch.object(*args, **kwargs)
        value = ctx.start()
        self.addCleanup(ctx.stop)
        return value

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.mock(config, "CONFIG", self.home / "settings" / "config")
        self.mock(cec.cec_edid, "addresses", return_value=ROUTE)
        self.adapter = self.mock(cec, "_adapter", return_value=DEVICE)
        self.worker = self.mock(cec, "_worker")
        self.upgrade = self.mock(shortcut, "upgrade_manual", return_value=False)
        self.refresh = self.mock(display, "dpms_refresh")
        self.wait = self.mock(cec.time, "sleep")
        self.output = StringIO()
        for ctx in (redirect_stdout(self.output), redirect_stderr(StringIO())):
            ctx.__enter__()
            self.addCleanup(ctx.__exit__, None, None, None)

    def command(self, action, *answers):
        args = cli.parser().parse_args(["cec", action])
        with patch("builtins.input", side_effect=answers):
            return args.handler(args)

    def test_readiness_and_incomplete_setup_have_no_side_effects(self):
        self.adapter.side_effect = RuntimeError("No adapter")
        self.worker.side_effect = RuntimeError(cec.INSTALL)
        self.assertEqual(self.command("status"), 0)
        self.assertEqual(self.command("setup"), 1)
        self.assertIn("2.3.0.0", self.output.getvalue())
        self.assertIn("No adapter", self.output.getvalue())
        self.assertIn("libcec", self.output.getvalue())
        self.assertEqual(self.worker.call_args_list, [call(), call()])
        self.upgrade.assert_not_called()
        self.assertEqual(list(self.home.iterdir()), [])

    def test_access_rule_is_scoped_and_printed_without_side_effects(self):
        self.assertEqual(self.command("udev-rule"), 0)
        self.assertEqual(self.output.getvalue(),
                         'SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", ATTRS{idVendor}=="2548", '
                         'ATTRS{idProduct}=="1001|1002", TAG+="uaccess"\n')
        self.adapter.assert_not_called()
        self.worker.assert_not_called()
        self.assertEqual(list(self.home.iterdir()), [])

    def test_opt_in_reload_number_change_repeat_and_disable(self):
        self.assertEqual(self.command("shortcut"), 0)
        self.refresh.assert_called_once_with(apply=True)
        self.assertEqual(self.command("setup", "", "y", "yes", "Y"), 0)
        self.wait.assert_called_once_with(8)
        self.upgrade.assert_called_once_with()
        self.assertEqual(cec._saved(), SAVED)
        self.assertEqual(cec._file().stat().st_mode & 0o777, 0o600)
        self.assertFalse(config.CONFIG.exists())
        self.adapter.return_value = (DEVICE[0], "/dev/ttyACM7")
        self.assertEqual(self.command("shortcut"), 0)
        self.assertEqual(self.command("shortcut"), 0)
        self.assertEqual(self.worker.call_args_list, [call(), call(DEVICE[1], "2.3.0.0"),
                                                      call("/dev/ttyACM7", "2.3.0.0")])
        self.assertEqual(self.refresh.call_count, 1)
        self.command("disable")
        self.assertIsNone(cec._saved())
        self.command("shortcut")
        self.assertEqual(self.refresh.call_count, 2)

    def test_cancel_or_unconfirmed_switch_preserves_previous_setup(self):
        cec._save(SAVED)
        self.upgrade.reset_mock()
        for answers in [("2.0.0.0", ""), ("2.0.0.0", "y", "n"), ("2.0.0.0", "y", "y", "n")]:
            self.command("setup", *answers)
            self.assertEqual(cec._saved(), SAVED)
        self.assertEqual(self.worker.call_args_list.count(call(DEVICE[1], "2.0.0.0")), 2)
        self.upgrade.assert_not_called()

    def test_test_only_and_unknown_route(self):
        cec.cec_edid.addresses.return_value = {}
        self.assertEqual(self.command("test", "2.A.0.0", "yes"), 0)
        self.worker.assert_called_with(DEVICE[1], "2.a.0.0")
        self.assertIsNone(cec._saved())
        self.upgrade.assert_not_called()

    def test_no_guess_for_multiple_outputs_or_invalid_routes(self):
        cec.cec_edid.addresses.return_value = dict(ROUTE, **{"card2-HDMI-A-1": "1.0.0.0"})
        for invalid in ("", "0.0.0.0", "2.0.2.0", "1", "1.0.0.0 tx"):
            with self.assertRaises(ValueError):
                self.command("setup", invalid)
        self.assertTrue(all(c == call() for c in self.worker.call_args_list))
        self.assertIsNone(cec._saved())

    def test_usb_change_during_countdown_does_not_send(self):
        self.adapter.side_effect = [DEVICE, ("1-6", DEVICE[1])]
        with self.assertRaisesRegex(RuntimeError, "port changed"):
            self.command("setup", "", "yes")
        self.worker.assert_called_once_with()
        self.assertIsNone(cec._saved())

    def test_reject_stale_route_but_allow_temporarily_unavailable_edid(self):
        cec._save(SAVED)
        cec.cec_edid.addresses.return_value = {"card1-HDMI-A-1": "1.0.0.0"}
        self.assertEqual(self.command("shortcut"), 1)
        self.refresh.assert_not_called()
        self.worker.assert_not_called()
        cec.cec_edid.addresses.return_value = {}
        self.assertEqual(self.command("shortcut"), 0)
        self.worker.assert_called_once_with(DEVICE[1], "2.3.0.0")

    def test_missing_adapter_does_not_blank_or_prevent_pro3_steam(self):
        cec._save(SAVED)
        self.adapter.side_effect = RuntimeError("Missing")
        self.mock(pro3.session, "active_desktop", return_value=True)
        self.mock(config, "load", return_value={})
        steam = self.mock(pro3.steam, "big_picture")
        self.assertTrue(pro3._action("refresh"))
        steam.assert_called_once_with({})
        self.worker.assert_not_called()
        self.refresh.assert_not_called()

    def test_failed_transmit_or_launcher_upgrade_cannot_enable(self):
        self.worker.side_effect = [None, RuntimeError("Send failed")]
        with self.assertRaisesRegex(RuntimeError, "Send failed"):
            self.command("setup", "", "y")
        self.upgrade.assert_not_called()
        self.worker.side_effect = None
        self.upgrade.side_effect = ValueError("Edited")
        with self.assertRaisesRegex(ValueError, "Edited"):
            self.command("setup", "", "y", "y", "y")
        self.assertIsNone(cec._saved())
        self.assertEqual([p.name for p in config.CONFIG.parent.iterdir()], ["startup.lock"])

    def test_corrupt_settings_fail_closed_and_allow_disable(self):
        cec._save(SAVED)
        for bad in ("{", "null", '{"address":"1.2.0.0","port":"1-4.2","connector":42}'):
            cec._file().write_text(bad)
            self.assertEqual(self.command("shortcut"), 1)
        self.worker.assert_not_called()
        self.refresh.assert_not_called()
        self.command("disable")
        self.assertIsNone(cec._saved())


class DetectionTests(unittest.TestCase):
    def test_scan_only_accessible_pulse_eight_serial_devices(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cec, "TTY", Path(tmp)), \
                patch.object(Path, "is_char_device", return_value=True), patch.object(os, "access") as access:
            def device(number, vendor, product):
                parent = Path(tmp) / f"1-{number}"
                interface = parent / "interface"
                interface.mkdir(parents=True)
                (parent / "idVendor").write_text(vendor)
                (parent / "idProduct").write_text(product)
                tty = Path(tmp) / f"ttyACM{number}"
                tty.mkdir()
                (tty / "device").symlink_to(interface)
            device(0, "1234", "1001")
            device(1, "2548", "1234")
            with self.assertRaisesRegex(RuntimeError, "No Pulse-Eight"):
                cec._adapter()
            device(2, "2548", "1001")
            access.return_value = False
            with self.assertRaisesRegex(RuntimeError, "pudgypad cec udev-rule"):
                cec._adapter()
            access.return_value = True
            self.assertEqual(cec._adapter(), ("1-2", "/dev/ttyACM2"))
            device(3, "2548", "1002")
            with self.assertRaisesRegex(RuntimeError, "Multiple"):
                cec._adapter()

    def test_isolated_worker_deadline_and_failure(self):
        with patch.object(subprocess, "run") as run:
            run.side_effect = subprocess.TimeoutExpired("worker", 15)
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                cec._worker(DEVICE[1], "2.3.0.0")
            self.assertEqual(run.call_args.args[0], ["/usr/bin/python3", "-I", "-B", str(cec.WORKER),
                                                     DEVICE[1], "2.3.0.0"])
            self.assertEqual(run.call_args.kwargs["timeout"], 15)
            run.side_effect = None
            run.return_value = subprocess.CompletedProcess([], 1, "", "Transmit failed")
            with self.assertRaisesRegex(RuntimeError, "Transmit failed"):
                cec._worker(DEVICE[1], "2.3.0.0")
            with self.assertRaisesRegex(RuntimeError, "bindings"):
                cec._worker()
