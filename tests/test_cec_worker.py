"""Exercise the isolated CEC command without importing a real adapter driver."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import sys
import unittest
from unittest.mock import Mock, call, patch

from src.button_buddy import cec_worker


TTY = "/dev/ttyACM12"


class CecWorkerTests(unittest.TestCase):
    def setUp(self):
        self.cec = Mock(LIBCEC_VERSION_CURRENT=0x080107, CEC_DEVICE_TYPE_RECORDING_DEVICE=1)
        self.config = self.cec.libcec_configuration.return_value
        self.create = self.cec.ICECAdapter.Create
        self.adapter = self.create.return_value
        self.adapter.Open.return_value = True
        self.adapter.GetLogicalAddresses.return_value.IsSet.side_effect = lambda n: n == 2
        self.adapter.CommandFromString.return_value = b"parsed command"
        self.adapter.Transmit.return_value = True

    def invoke(self, *args, success=True):
        out, err = StringIO(), StringIO()
        with patch.dict(sys.modules, {"cec": self.cec}), redirect_stderr(err), redirect_stdout(out):
            result = cec_worker.main(args)
        self.assertEqual(out.getvalue(), "")
        if success:
            self.assertEqual(result, 0, err.getvalue())
            self.assertEqual(err.getvalue(), "")
        else:
            self.assertNotEqual(result, 0)
            self.assertEqual(len(err.getvalue().splitlines()), 1)
        return err.getvalue()

    def test_probe_does_not_initialize_or_detect_adapters(self):
        self.invoke()
        self.assertEqual(self.cec.ICECAdapter.mock_calls, [])

    def test_probe_rejects_missing_or_partial_binding(self):
        self.cec.ICECAdapter.Transmit = None
        self.invoke(success=False)
        self.create.assert_not_called()
        self.cec = None
        self.invoke(success=False)

    def test_only_broadcasts_pc_route_from_allocated_recorder(self):
        self.invoke(TTY, "2.3.0.0")
        self.assertEqual(self.config.clientVersion, self.cec.LIBCEC_VERSION_CURRENT)
        self.assertEqual(self.config.iPhysicalAddress, 0x2300)
        self.assertEqual(self.config.bActivateSource, 0)
        self.assertEqual(self.config.bAutoWakeAVR, 0)
        self.config.wakeDevices.Clear.assert_called_once_with()
        self.config.powerOffDevices.Clear.assert_called_once_with()
        self.config.deviceTypes.Add.assert_called_once_with(1)
        self.create.assert_called_once_with(self.config)
        self.assertEqual(self.adapter.method_calls, [
            call.Open(TTY), call.GetLogicalAddresses(), call.CommandFromString("2F:82:23:00"),
            call.Transmit(b"parsed command"), call.Close(),
        ])

    def test_third_recording_slot_and_both_hex_route_bytes(self):
        self.adapter.GetLogicalAddresses.return_value.IsSet.side_effect = lambda n: n == 9
        self.invoke(TTY, "a.2.B.3")
        self.adapter.CommandFromString.assert_called_once_with("9F:82:A2:B3")

    def test_invalid_arguments_never_open_the_adapter(self):
        for args in ((TTY,), (TTY, "2.0.0.0", "extra"), ("/dev/tty0", "2.0.0.0"),
                     (TTY, "0.0.0.0"), (TTY, "2.0.1.0"), (TTY, "f.f.f.f"), (TTY, "2.3.0.0\n")):
            with self.subTest(args=args):
                self.invoke(*args, success=False)
        self.create.assert_not_called()

    def test_open_failure_or_unassigned_address_prevents_transmit(self):
        self.adapter.Open.return_value = False
        self.invoke(TTY, "2.3.0.0", success=False)
        self.adapter.Open.return_value = True
        self.adapter.GetLogicalAddresses.return_value.IsSet.side_effect = lambda n: n == 4
        self.invoke(TTY, "2.3.0.0", success=False)
        self.adapter.Transmit.assert_not_called()
        self.assertEqual(self.adapter.Close.call_count, 2)

    def test_transmission_failure_closes_without_retry(self):
        self.adapter.Transmit.return_value = False
        self.invoke(TTY, "2.3.0.0", success=False)
        self.adapter.Transmit.assert_called_once()
        self.adapter.Close.assert_called_once()

    def test_binding_exception_closes_without_echoing_details(self):
        self.adapter.Transmit.side_effect = RuntimeError("private hardware details")
        message = self.invoke(TTY, "2.3.0.0", success=False)
        self.assertNotIn("private", message)
        self.adapter.Transmit.assert_called_once()
        self.adapter.Close.assert_called_once()
