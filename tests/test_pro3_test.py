"""A service may only mute its own current connection, once per review."""
from concurrent.futures import ThreadPoolExecutor
import os
import select
import socket
import unittest
from unittest.mock import MagicMock, patch

from src.button_buddy import pro3_test as t

PAD = ("/dev/input/event8", "1-1", "2dc8:310b", "xinput")


class ProtocolTests(unittest.TestCase):
    def test_stale_busy_and_replayed_requests_never_rearm(self):
        with patch.object(t, "_now", return_value=100) as now:
            window = t.Window()
            start = t._START.pack(window.challenge, 100.5)
            for bad in (b"", b"status!", start[:-1], t._START.pack(window.challenge, 99.5),
                        t._START.pack(window.challenge, 101), t._START.pack(b"x", 100.5)):
                self.assertIsNone(window.respond(bad, True))
            self.assertIsNone(window.respond(start, False))
            self.assertEqual(window.until, 0)
            self.assertTrue(window.respond(start, True))
            self.assertIsNone(window.respond(t._START.pack(window.challenge, 100.5), True))
            now.return_value = 125
            self.assertIsNone(window.respond(t._START.pack(t._START.unpack(start)[0], 125.3), True))
            self.assertEqual(window.until, 120)
            self.assertTrue(window.respond(t._START.pack(window.challenge, 125.3), True))
            self.assertEqual(window.until, 145)

    def test_wrong_user_or_pid_and_missing_acknowledgement_are_refused(self):
        pid, uid = os.getpid(), os.geteuid()
        probe, window = t.Probe(pid, *PAD), t.Window()
        listener, client = MagicMock(), MagicMock()
        listener.accept.return_value = (client, None)
        client.__enter__.return_value = client
        client.getsockopt.return_value = t._CREDENTIALS.pack(pid, uid + 1, 0)
        window.serve(listener, True)
        client.recv.assert_not_called()
        client.sendall.assert_not_called()
        with patch.object(socket, "socket", return_value=client):
            self.assertIsNone(probe.query())
            client.getsockopt.return_value = t._CREDENTIALS.pack(pid + 1, uid, 0)
            self.assertIsNone(probe.query())
            client.sendall.assert_not_called()
            client.getsockopt.return_value = t._CREDENTIALS.pack(pid, uid, 0)
            client.recv.return_value = window.respond(b"status", True)
            self.assertFalse(probe.query()["ready"])
            self.assertIsNone(probe.query(start=True))
            client.recv.side_effect = socket.timeout()
            self.assertIsNone(probe.query(start=True))

    def test_scope_is_connection_specific_and_reconnect_discards_test(self):
        pid = os.getpid()
        address = t.Probe(pid, *PAD).address
        for index, change in enumerate((pid + 1, "/dev/input/event9", "1-2", "2dc8:3109", "switch")):
            args = [pid, *PAD]
            args[index] = change
            self.assertNotEqual(t.Probe(*args).address, address)
        previous = t.Window()
        stale = t._START.pack(previous.challenge, t._now() + 0.5)
        self.assertIsNone(t.Window().respond(stale, True))

    def test_linux_socket_acknowledges_only_live_service(self):
        # Sandboxed development hosts can prohibit local sockets entirely.
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as check:
                check.bind(b"\0pudgypad-test-probe-" + str(os.getpid()).encode())
        except PermissionError as exc:
            self.skipTest(str(exc))
        window, probe = t.Window(), t.Probe(os.getpid(), *PAD)
        with t.listen(*PAD) as listener, ThreadPoolExecutor(max_workers=1) as pool:
            self.assertIsNotNone(listener)

            def query(start=False):
                result = pool.submit(probe.query, start=start)
                self.assertTrue(select.select([listener], [], [], 1)[0])
                window.serve(listener, True)
                return result.result(timeout=1)

            self.assertFalse(query()["ready"])
            self.assertTrue(query(True)["ready"])
            window.seen.add("home")
            self.assertTrue(query()["home"])
        self.assertIsNone(probe.query())
