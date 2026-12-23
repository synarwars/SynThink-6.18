#!/usr/bin/env python3
import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("inspect_avb_vbmeta.py")
SPEC = importlib.util.spec_from_file_location("avb_vbmeta", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def vbmeta():
    data = bytearray(256 + 64 + 64)
    data[:4] = b"AVB0"
    struct.pack_into(">IIQQI", data, 4, 1, 0, 64, 64, 1)
    struct.pack_into(">QQ", data, 32, 0, 32)
    struct.pack_into(">QQ", data, 48, 32, 32)
    struct.pack_into(">QQ", data, 64, 0, 32)
    struct.pack_into(">QQ", data, 80, 32, 0)
    struct.pack_into(">Q", data, 96, 7)
    struct.pack_into(">I", data, 120, 0)
    struct.pack_into(">I", data, 124, 0)
    struct.pack_into(">QQ", data, 112, 32, 32)
    return bytes(data)


class AvbVbmetaTests(unittest.TestCase):
    def test_accepts_bounded_signed_header(self):
        report = MODULE.inspect_vbmeta(vbmeta())
        self.assertEqual(report["magic"], "AVB0")
        self.assertEqual(report["declared_size"], len(vbmeta()))
        self.assertEqual(report["rollback_index"], 7)

    def test_rejects_bad_magic(self):
        with self.assertRaisesRegex(MODULE.AvbError, "AVB0"):
            MODULE.inspect_vbmeta(b"NOPE" + bytes(300))

    def test_rejects_truncated_header(self):
        with self.assertRaises(MODULE.AvbError):
            MODULE.inspect_vbmeta(b"AVB0")

    def test_rejects_block_overrun(self):
        data = bytearray(vbmeta())
        struct.pack_into(">Q", data, 12, 0x1000)
        with self.assertRaisesRegex(MODULE.AvbError, "beyond image"):
            MODULE.inspect_vbmeta(bytes(data))

    def test_rejects_descriptor_region_overrun(self):
        data = bytearray(vbmeta())
        struct.pack_into(">QQ", data, 112, 63, 2)
        with self.assertRaisesRegex(MODULE.AvbError, "descriptors"):
            MODULE.inspect_vbmeta(bytes(data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
