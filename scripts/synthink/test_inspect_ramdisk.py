#!/usr/bin/env python3
import gzip
import importlib.util
import lzma
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("inspect_ramdisk.py")
SPEC = importlib.util.spec_from_file_location("ramdisk_inspector", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def cpio_entry(name, payload=b"", mode=0o100644, magic=b"070701"):
    fields = [1, mode, 0, 0, 1, 0, len(payload), 0, 0, 0, 0,
              len(name.encode()) + 1, sum(payload) & 0xffffffff]
    header = magic + b"".join(f"{value:08x}".encode() for value in fields)
    record = header + name.encode() + b"\x00"
    record += bytes((-len(record)) % 4)
    record += payload
    record += bytes((-len(record)) % 4)
    return record


def make_archive():
    return (cpio_entry("init", b"#!/init\n", 0o100755) +
            cpio_entry("vendor/etc/fstab.qcom", b"/dev/block/test", 0o100644,
                       b"070702") +
            cpio_entry("TRAILER!!!"))


class RamdiskInspectorTests(unittest.TestCase):
    def test_uncompressed_newc_and_crc(self):
        report = MODULE.inspect_ramdisk(make_archive())
        self.assertEqual(report["compression"], "none")
        self.assertTrue(report["has_init"])
        self.assertEqual(report["fstab_candidates"], ["vendor/etc/fstab.qcom"])
        self.assertEqual(report["entry_count"], 2)
        self.assertEqual(report["entries"][0]["type"], "file")

    def test_gzip_archive(self):
        report = MODULE.inspect_ramdisk(gzip.compress(make_archive()))
        self.assertEqual(report["compression"], "gzip")
        self.assertTrue(report["has_init"])

    def test_xz_archive(self):
        report = MODULE.inspect_ramdisk(lzma.compress(make_archive()))
        self.assertEqual(report["compression"], "xz")

    def test_lzma_alone_archive(self):
        report = MODULE.inspect_ramdisk(
            lzma.compress(make_archive(), format=lzma.FORMAT_ALONE)
        )
        self.assertEqual(report["compression"], "lzma")
        self.assertTrue(report["has_init"])

    def test_corrupt_gzip_is_reported_as_ramdisk_error(self):
        data = bytearray(gzip.compress(make_archive()))
        data[-8] ^= 0x01
        with self.assertRaisesRegex(MODULE.RamdiskError, "invalid gzip"):
            MODULE.inspect_ramdisk(bytes(data))

    def test_nonempty_cpio_trailer_rejected(self):
        data = cpio_entry("TRAILER!!!", b"unexpected")
        with self.assertRaisesRegex(MODULE.RamdiskError, "trailer"):
            MODULE.inspect_ramdisk(data)

    def test_truncated_header_rejected(self):
        with self.assertRaises(MODULE.RamdiskError):
            MODULE.inspect_ramdisk(b"070701")

    def test_unterminated_name_rejected(self):
        data = bytearray(cpio_entry("init"))
        data[110 + 4] = ord("X")
        with self.assertRaises(MODULE.RamdiskError):
            MODULE.inspect_ramdisk(bytes(data))

    def test_payload_overrun_rejected(self):
        data = bytearray(cpio_entry("init", b"abc"))
        struct.pack_into(">I", data, 6 + 6 * 8, 0x1000)
        with self.assertRaises(MODULE.RamdiskError):
            MODULE.inspect_ramdisk(bytes(data))

    def test_crc_mismatch_rejected(self):
        data = bytearray(cpio_entry("test", b"data", magic=b"070702") + cpio_entry("TRAILER!!!"))
        data[116] ^= 1
        with self.assertRaisesRegex(MODULE.RamdiskError, "CRC mismatch"):
            MODULE.inspect_ramdisk(bytes(data))

    def test_compressed_output_limit_is_enforced(self):
        original_limit = MODULE.MAX_DECOMPRESSED_SIZE
        MODULE.MAX_DECOMPRESSED_SIZE = 32
        try:
            with self.assertRaisesRegex(MODULE.RamdiskError, "size limit"):
                MODULE.inspect_ramdisk(gzip.compress(b"A" * 4096))
            with self.assertRaisesRegex(MODULE.RamdiskError, "size limit"):
                MODULE.inspect_ramdisk(lzma.compress(b"A" * 4096))
        finally:
            MODULE.MAX_DECOMPRESSED_SIZE = original_limit

    def test_lz4_is_reported_not_misparsed(self):
        with self.assertRaisesRegex(MODULE.RamdiskError, "LZ4"):
            MODULE.inspect_ramdisk(b"\x04\x22\x4d\x18" + bytes(16))


if __name__ == "__main__":
    unittest.main()
