"""Short-lived shortcut checks inside one running Pro 3 input relay.

Linux abstract sequenced-packet sockets disappear on close. Only the desktop
UID may ask, and the caller checks the PID reported by the user service.
No files, event streams, or additional input device handles are involved.
"""
from contextlib import contextmanager
import hashlib
import math
import os
import secrets
import socket
import struct
import time


DURATION = 20
GRACE = 2  # absorb late presses while the last browser status clears
_FLAGS = ("home", "refresh", "suspend")
_START = struct.Struct("!32sd")  # single-use challenge and request deadline
_STATUS = struct.Struct("!32sd???")  # next challenge, test deadline, seen flags
_CREDENTIALS = struct.Struct("iII")


def _now():
    # Suspend must not extend a test or bring an old start request back to life.
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def _address(pid, node, port, identity, layout):
    scope = (os.geteuid(), pid, node, port, identity, layout)
    return b"\0pudgypad-pro3-" + hashlib.sha256(repr(scope).encode()).digest()


def _peer(sock, expected_pid=None):
    credentials = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, _CREDENTIALS.size)
    pid, uid, _ = _CREDENTIALS.unpack(credentials)
    return uid == os.geteuid() and (expected_pid is None or pid == expected_pid)


class Probe:
    """One checked service connection. A review can arm it just once."""

    def __init__(self, pid, node, port, identity, layout):
        self.pid = pid
        self.address = _address(pid, node, port, identity, layout)
        self.challenge = None

    def query(self, *, start=False):
        if not self.pid or (start and self.challenge is None):
            return None
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as sock:
                sock.settimeout(0.5)
                sock.connect(self.address)
                if not _peer(sock, self.pid):
                    return None
                request = _START.pack(self.challenge, _now() + 0.5) if start else b"status"
                sock.sendall(request)
                data = sock.recv(_STATUS.size + 1)
        except OSError:
            return None
        if len(data) != _STATUS.size:
            return None
        challenge, deadline, *seen = _STATUS.unpack(data)
        now = _now()
        if not 0 <= deadline <= now + DURATION or (start and challenge == self.challenge):
            return None
        self.challenge = challenge
        remaining = max(0, math.ceil(deadline - now))
        return dict(zip(_FLAGS, seen), ready=remaining > 0, remaining=remaining)


class Window:
    """Owned by the input thread so an acknowledgement cannot race a key."""

    def __init__(self):
        self.challenge = secrets.token_bytes(32)
        self.until = self.started = self.last_stamp = 0
        self.seen = set()

    def respond(self, request, idle):
        now = _now()
        if request != b"status":
            if len(request) != _START.size:
                return None
            token, expires = _START.unpack(request)
            if (not idle or not now < expires <= now + 0.5 or token != self.challenge
                    or (self.until and now < self.until + GRACE)):
                return None
            self.challenge = secrets.token_bytes(32)
            self.seen.clear()
            self.started = time.time()
            self.last_stamp = self.started + DURATION + GRACE
            self.until = now + DURATION
        return _STATUS.pack(self.challenge, self.until, *(name in self.seen for name in _FLAGS))

    def masks(self, stamp):
        # A buffered Home-down from the test can arrive after its deadline.
        return self.until > 0 and (_now() < self.until + GRACE or self.started <= stamp <= self.last_stamp)

    def observe(self, name, down, stamp):
        if (_now() < self.until and self.started <= down <= stamp <= down + 3
                and 0 <= time.time() - stamp <= 1):
            self.seen.add(name)

    def serve(self, listener, idle):
        # Never let a slow or closed client interrupt normal game input.
        try:
            with listener.accept()[0] as client:
                client.settimeout(0.02)
                if _peer(client):
                    reply = self.respond(client.recv(_START.size + 1), idle)
                    if reply:
                        client.sendall(reply)
        except OSError:
            pass


@contextmanager
def listen(node, port, identity, layout):
    """A blocked local socket disables testing only, never the saved layout."""
    listener = None
    try:
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        listener.bind(_address(os.getpid(), node, port, identity, layout))
        listener.listen(4)
        listener.setblocking(False)
    except OSError:
        if listener is not None:
            listener.close()
        yield None
        return
    with listener:
        yield listener
