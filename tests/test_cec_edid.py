"""Synthetic EDIDs and DRM ports for CEC address detection."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.button_buddy import cec_edid


HDMI = b"\x65\x03\x0c\x00\x23\x00"


def checksum(block):
    block = block[:127].ljust(127, b"\x00")
    return block + bytes([-sum(block) % 256])


def cta(payload):
    return checksum(bytes([2, 3, len(payload) + 4, 0]) + payload)


def edid(*extensions):
    header = b"\x00\xff\xff\xff\xff\xff\xff\x00"
    return checksum(header.ljust(126, b"\x00") + bytes([len(extensions)])) + b"".join(extensions)


class CecEdidTests(unittest.TestCase):
    def test_valid_source_paths(self):
        for path in ("1.0.0.0", "f.A.0.0", "2.3.4.5"):
            self.assertTrue(cec_edid.valid_address(path), path)
        for path in ("0.0.0.0", "F.F.f.f", "0.2.0.0", "1.0.1.0", "1.2.0.3",
                     "2", "2000", "10.0.0.0", "g.0.0.0", "1.0.0.0\n", None, 1234):
            self.assertFalse(cec_edid.valid_address(path), path)

    def test_only_connected_hdmi_a_ports_with_a_readable_address(self):
        with TemporaryDirectory() as tmp, patch.object(cec_edid, "DRM", Path(tmp)):
            for name, status, data in (
                ("card1-HDMI-A-1", b"connected", edid(checksum(b"\xf0"), cta(b"\x21\x01" + HDMI))),
                ("card2-HDMI-A-10", b"connected", edid(cta(HDMI[:4] + b"\xab\xc0"))),
                ("card1-HDMI-A-2", b"disconnected", edid(cta(HDMI))),
                ("card1-HDMI-A-3", b"connected", None),
                ("card1-HDMI-A-4", b"\xff", edid(cta(HDMI))),
                ("card1-HDMI-A-5", b"connected", edid(cta(b""))),
                ("card1-DP-1", b"connected", edid(cta(HDMI))),
                ("card1-HDMI-B-1", b"connected", edid(cta(HDMI))),
            ):
                port = Path(tmp) / name
                port.mkdir()
                (port / "status").write_bytes(status + b"\n")
                if data is not None:
                    (port / "edid").write_bytes(data)
            self.assertEqual(cec_edid.addresses(), {"card1-HDMI-A-1": "2.3.0.0",
                                                    "card2-HDMI-A-10": "a.b.c.0"})
        with patch.object(cec_edid, "DRM", Path(tmp)):
            self.assertEqual(cec_edid.addresses(), {})

    def test_reject_bad_checksums_counts_and_lengths(self):
        good = edid(cta(HDMI))
        for index in (12, 140):
            damaged = bytearray(good)
            damaged[index] ^= 1
            self.assertIsNone(cec_edid._address(damaged))
        for data in (b"", good[:127], good[:-1], good + cta(HDMI),
                     checksum(b"\x01" + good[1:128]) + good[128:],
                     edid(checksum(b"\x02\x03\x80\x00" + HDMI)), edid(cta(HDMI[:-1])),
                     edid(cta(HDMI + b"\x62")), edid(cta(b"\x64" + HDMI[1:-1]))):
            self.assertIsNone(cec_edid._address(data))

    def test_no_guessing_from_unrelated_invalid_or_conflicting_blocks(self):
        for block in (checksum(b"\x02\x03\x04\x00" + HDMI), checksum(b"\x70\x03\x0a\x00" + HDMI),
                      cta(b"\x25" + HDMI[1:]), cta(b"\x65\x00\x0c\x03\x23\x00"),
                      cta(HDMI[:4] + b"\x10\x10"), cta(HDMI[:4] + b"\xff\xff"),
                      cta(HDMI[:4] + b"\x00\x00"), cta(HDMI + HDMI[:4] + b"\x20\x00")):
            self.assertIsNone(cec_edid._address(edid(block)))
